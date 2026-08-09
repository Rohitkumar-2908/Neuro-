// pose-engine.js — camera now lives on the server (camera_worker.py via
// OpenCV + MediaPipe). This file's job shrank to: tell the server to
// start/stop the shared camera, point an <img> tag at the MJPEG stream for
// display, and poll /api/pose-data for landmarks/angles/form to hand to
// whichever game/exercise/puzzle script is listening. Same onFrame(frame)
// contract as before, so kids-games.js / adult-exercises.js / stem-puzzles.js
// barely had to change.
(function () {
  const POLL_INTERVAL_MS = 66; // ~15 polls/sec — plenty for game logic, light on the server

  function toCamel(snakeAngles) {
    return {
      leftKnee: snakeAngles.left_knee,
      rightKnee: snakeAngles.right_knee,
      leftElbow: snakeAngles.left_elbow,
      rightElbow: snakeAngles.right_elbow,
      leftElbowShoulderHip: snakeAngles.left_elbow_shoulder_hip,
      rightElbowShoulderHip: snakeAngles.right_elbow_shoulder_hip,
      wristBalance: snakeAngles.wrist_balance,
      hipLineDeviation: snakeAngles.hip_line_deviation,
      leftWristShoulderGap: snakeAngles.left_wrist_shoulder_gap,
      rightWristShoulderGap: snakeAngles.right_wrist_shoulder_gap,
    };
  }

  class PoseEngine {
    constructor({ imgEl, onFrame, onError }) {
      this.imgEl = imgEl;
      this.onFrame = onFrame || (() => {});
      this.onError = onError || (() => {});
      this.pollTimer = null;
      this.running = false;
    }

    async start() {
      const res = await window.NPFetch("/api/camera/start", { method: "POST" });
      const data = await res.json();
      if (!res.ok || !data.camera_ok) {
        throw new Error(data.error || "Couldn't start the server-side camera.");
      }

      if (this.imgEl) {
        this.imgEl.src = "/video_feed?t=" + Date.now();
      }

      this.running = true;
      this._poll();
    }

    async _poll() {
      if (!this.running) return;
      try {
        const res = await fetch("/api/pose-data");
        const data = await res.json();
        if (data.camera_ok === false && data.error) {
          this.onError(data.error);
        }
        this.onFrame({
          landmarks: data.landmarks,
          angles: toCamel(data.angles || {}),
          form: { accuracyScore: (data.form || {}).accuracy_score || 0 },
          fps: data.fps || 0,
          latencyMs: data.latency_ms || 0,
        });
      } catch (err) {
        // transient network hiccup — just try again next tick
      }
      this.pollTimer = setTimeout(() => this._poll(), POLL_INTERVAL_MS);
    }

    stop() {
      this.running = false;
      if (this.pollTimer) clearTimeout(this.pollTimer);
      if (this.imgEl) this.imgEl.src = "";
      window.NPFetch("/api/camera/stop", { method: "POST" }).catch(() => {});
    }
  }

  window.PoseEngine = PoseEngine;
})();
