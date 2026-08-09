"""
camera_worker.py — the webcam now lives entirely on the server side.

Why: browser camera permissions (getUserMedia) kept failing in practice —
blocked permissions, non-HTTPS network IPs, OS-level camera locks, etc.
This module sidesteps all of that: OpenCV opens the physical webcam
attached to the machine running `python app.py`, MediaPipe's
PoseLandmarker runs on each frame right here in Python, and the skeleton
overlay is drawn directly onto the JPEG frames before they're streamed to
the browser over plain HTTP (multipart MJPEG) or read as fresh JSON. The
browser never asks for camera permission because it never touches the
camera — it just displays an <img> tag and polls a JSON endpoint.

Trade-off, stated plainly: this assumes ONE physical camera on the host
machine, shared by whoever is using the app on that machine (the normal
case for a family running this locally). It is not built for many
concurrent remote users each wanting their own separate camera feed.
"""

from __future__ import annotations

import threading
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import vision as mp_vision
from mediapipe.tasks.python.core.base_options import BaseOptions

from lib.angles import assess_form, compute_joint_angles
from lib.pose_topology import POSE_CONNECTIONS

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
    "pose_landmarker_lite/float16/1/pose_landmarker_lite.task"
)
MODEL_CACHE_PATH = Path(__file__).resolve().parent / "models" / "pose_landmarker_lite.task"


def _ensure_model() -> str:
    MODEL_CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
    if not MODEL_CACHE_PATH.exists():
        urllib.request.urlretrieve(MODEL_URL, MODEL_CACHE_PATH)
    return str(MODEL_CACHE_PATH)


@dataclass
class PoseSnapshot:
    """What /api/pose-data hands to the browser each poll."""

    landmarks: Optional[List[dict]] = None
    angles: dict = field(default_factory=dict)
    form: dict = field(default_factory=dict)
    fps: int = 0
    latency_ms: int = 0
    camera_ok: bool = False
    error: Optional[str] = None

    def to_json(self) -> dict:
        return {
            "landmarks": self.landmarks,
            "angles": self.angles,
            "form": self.form,
            "fps": self.fps,
            "latency_ms": self.latency_ms,
            "camera_ok": self.camera_ok,
            "error": self.error,
        }


class CameraWorker:
    """A single background thread that owns the webcam. `acquire()`/`release()`
    are reference-counted so multiple open tabs share one camera cleanly."""

    def __init__(self, camera_index: int = 0) -> None:
        self._camera_index = camera_index
        self._thread: Optional[threading.Thread] = None
        self._running = False
        self._lock = threading.Lock()
        self._ref_count = 0

        self._latest_jpeg: Optional[bytes] = None
        self._latest_snapshot = PoseSnapshot()
        self._fps_samples: list = []
        self._video_timestamp_ms = 0
        self._start_error: Optional[str] = None

    def acquire(self) -> PoseSnapshot:
        with self._lock:
            self._ref_count += 1
            already_running = self._running
        if not already_running:
            self._start()
        return self.snapshot()

    def release(self) -> None:
        with self._lock:
            self._ref_count = max(0, self._ref_count - 1)
            should_stop = self._ref_count == 0
        if should_stop:
            self._stop()

    def _start(self) -> None:
        with self._lock:
            if self._running:
                return
            self._running = True
            self._start_error = None

        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

        for _ in range(60):
            time.sleep(0.05)
            with self._lock:
                if self._latest_snapshot.camera_ok or self._start_error:
                    break

    def _stop(self) -> None:
        with self._lock:
            self._running = False
        if self._thread:
            self._thread.join(timeout=2)
            self._thread = None
        with self._lock:
            self._latest_jpeg = None
            self._latest_snapshot = PoseSnapshot()
            self._fps_samples = []
            self._video_timestamp_ms = 0

    def _run(self) -> None:
        try:
            cap = cv2.VideoCapture(self._camera_index)
            cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
            cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
            if not cap.isOpened():
                raise RuntimeError(
                    "Could not open the webcam. Check that it's plugged in, not in use "
                    "by another app (Zoom, Teams, etc.), and that this process has "
                    "camera permission at the OS level (System Settings on macOS, "
                    "Privacy > Camera on Windows)."
                )
            model_path = _ensure_model()
            landmarker = mp_vision.PoseLandmarker.create_from_options(
                mp_vision.PoseLandmarkerOptions(
                    base_options=BaseOptions(model_asset_path=model_path),
                    running_mode=mp_vision.RunningMode.VIDEO,
                    num_poses=1,
                    min_pose_detection_confidence=0.5,
                    min_pose_presence_confidence=0.5,
                    min_tracking_confidence=0.5,
                )
            )
        except Exception as err:  # noqa: BLE001
            with self._lock:
                self._start_error = str(err)
                self._running = False
                self._latest_snapshot = PoseSnapshot(camera_ok=False, error=str(err))
            return

        while True:
            with self._lock:
                if not self._running:
                    break
            ok, bgr = cap.read()
            if not ok:
                time.sleep(0.02)
                continue

            t0 = time.perf_counter()
            rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            self._video_timestamp_ms += 1
            result = landmarker.detect_for_video(mp_image, self._video_timestamp_ms)
            t1 = time.perf_counter()

            landmarks = None
            if result.pose_landmarks:
                landmarks = [
                    {"x": lm.x, "y": lm.y, "z": lm.z, "visibility": getattr(lm, "visibility", 1.0)}
                    for lm in result.pose_landmarks[0]
                ]

            angles = compute_joint_angles(landmarks)
            form = assess_form(angles)

            annotated = _draw_skeleton(bgr, landmarks, form["accuracy_score"])
            annotated = cv2.flip(annotated, 1)
            ok_encode, jpeg = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 80])

            self._fps_samples.append(t1)
            while len(self._fps_samples) > 30:
                self._fps_samples.pop(0)
            fps = 0
            if len(self._fps_samples) >= 2:
                window = self._fps_samples[-1] - self._fps_samples[0]
                fps = round((len(self._fps_samples) - 1) / window) if window > 0 else 0

            with self._lock:
                if ok_encode:
                    self._latest_jpeg = jpeg.tobytes()
                self._latest_snapshot = PoseSnapshot(
                    landmarks=landmarks, angles=angles, form=form,
                    fps=fps, latency_ms=round((t1 - t0) * 1000), camera_ok=True,
                )

        cap.release()
        landmarker.close()

    def snapshot(self) -> PoseSnapshot:
        with self._lock:
            if self._start_error:
                return PoseSnapshot(camera_ok=False, error=self._start_error)
            return self._latest_snapshot

    def latest_jpeg(self) -> Optional[bytes]:
        with self._lock:
            return self._latest_jpeg

    def mjpeg_stream(self):
        boundary = b"--frame"
        placeholder = _placeholder_jpeg("Waiting for camera...")
        while True:
            with self._lock:
                running = self._running
            if not running:
                break
            jpeg = self.latest_jpeg() or placeholder
            yield boundary + b"\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n"
            time.sleep(1 / 30)


def _draw_skeleton(bgr: np.ndarray, landmarks, accuracy_score: int) -> np.ndarray:
    if not landmarks:
        return bgr
    h, w = bgr.shape[:2]
    good = accuracy_score >= 70
    color = (129, 185, 16) if good else (133, 113, 251)  # BGR: emerald / coral

    def px(lm):
        return int(lm["x"] * w), int(lm["y"] * h)

    for a, b in POSE_CONNECTIONS:
        if a >= len(landmarks) or b >= len(landmarks):
            continue
        la, lb = landmarks[a], landmarks[b]
        if la.get("visibility", 1) < 0.3 or lb.get("visibility", 1) < 0.3:
            continue
        cv2.line(bgr, px(la), px(lb), color, 3, cv2.LINE_AA)

    for lm in landmarks:
        if lm.get("visibility", 1) < 0.3:
            continue
        cv2.circle(bgr, px(lm), 5, color, -1, cv2.LINE_AA)

    return bgr


def _placeholder_jpeg(message: str) -> bytes:
    img = np.full((480, 640, 3), 24, dtype=np.uint8)
    cv2.putText(img, message, (60, 240), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (200, 200, 200), 2, cv2.LINE_AA)
    ok, jpeg = cv2.imencode(".jpg", img)
    return jpeg.tobytes() if ok else b""


# One camera, shared by the whole process — see the module docstring.
camera_worker = CameraWorker()
