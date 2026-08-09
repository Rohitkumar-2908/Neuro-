"""
lib/angles.py — joint-angle math shared by camera_worker.py (server-side
pose processing) and the JSON it hands to /api/pose-data. Landmarks here
are plain dicts ({"x", "y", "z", "visibility"}) rather than objects, so
results serialize straight to JSON with no extra conversion step.
"""

from __future__ import annotations

import math
from typing import Dict, List, Optional

from lib.pose_topology import (
    LEFT_ANKLE, LEFT_ELBOW, LEFT_HIP, LEFT_KNEE, LEFT_SHOULDER, LEFT_WRIST,
    RIGHT_ANKLE, RIGHT_ELBOW, RIGHT_HIP, RIGHT_KNEE, RIGHT_SHOULDER, RIGHT_WRIST,
)

MIN_VISIBILITY = 0.4
SQUAT_DEPTH_THRESHOLD = 100
JUMPING_JACK_THRESHOLD = 150
BALANCE_TOLERANCE = 12


def _visible(lm: Optional[dict]) -> bool:
    return lm is not None and lm.get("visibility", 1.0) >= MIN_VISIBILITY


def angle_between(a: dict, b: dict, c: dict) -> float:
    abx, aby = a["x"] - b["x"], a["y"] - b["y"]
    cbx, cby = c["x"] - b["x"], c["y"] - b["y"]
    dot = abx * cbx + aby * cby
    mag_ab = math.hypot(abx, aby)
    mag_cb = math.hypot(cbx, cby)
    if mag_ab == 0 or mag_cb == 0:
        return 0.0
    cos_angle = min(1.0, max(-1.0, dot / (mag_ab * mag_cb)))
    return math.degrees(math.acos(cos_angle))


def compute_joint_angles(landmarks: Optional[List[dict]]) -> Dict[str, Optional[float]]:
    empty = {
        "left_knee": None, "right_knee": None,
        "left_elbow": None, "right_elbow": None,
        "left_elbow_shoulder_hip": None, "right_elbow_shoulder_hip": None,
        "wrist_balance": None, "hip_line_deviation": None,
        "left_wrist_shoulder_gap": None, "right_wrist_shoulder_gap": None,
    }
    if not landmarks or len(landmarks) < 33:
        return empty

    l_hip, l_knee, l_ankle = landmarks[LEFT_HIP], landmarks[LEFT_KNEE], landmarks[LEFT_ANKLE]
    r_hip, r_knee, r_ankle = landmarks[RIGHT_HIP], landmarks[RIGHT_KNEE], landmarks[RIGHT_ANKLE]
    l_shoulder, l_elbow, l_wrist = landmarks[LEFT_SHOULDER], landmarks[LEFT_ELBOW], landmarks[LEFT_WRIST]
    r_shoulder, r_elbow, r_wrist = landmarks[RIGHT_SHOULDER], landmarks[RIGHT_ELBOW], landmarks[RIGHT_WRIST]

    left_knee = angle_between(l_hip, l_knee, l_ankle) if all(map(_visible, (l_hip, l_knee, l_ankle))) else None
    right_knee = angle_between(r_hip, r_knee, r_ankle) if all(map(_visible, (r_hip, r_knee, r_ankle))) else None

    left_elbow = angle_between(l_shoulder, l_elbow, l_wrist) if all(map(_visible, (l_shoulder, l_elbow, l_wrist))) else None
    right_elbow = angle_between(r_shoulder, r_elbow, r_wrist) if all(map(_visible, (r_shoulder, r_elbow, r_wrist))) else None

    left_esh = angle_between(l_wrist, l_shoulder, l_hip) if all(map(_visible, (l_wrist, l_shoulder, l_hip))) else None
    right_esh = angle_between(r_wrist, r_shoulder, r_hip) if all(map(_visible, (r_wrist, r_shoulder, r_hip))) else None

    wrist_balance = None
    if all(map(_visible, (l_wrist, r_wrist, l_shoulder, r_shoulder))):
        span = math.hypot(l_shoulder["x"] - r_shoulder["x"], l_shoulder["y"] - r_shoulder["y"]) or 1.0
        wrist_balance = (abs(l_wrist["y"] - r_wrist["y"]) / span) * 100

    left_wrist_shoulder_gap = abs(l_wrist["y"] - l_shoulder["y"]) if all(map(_visible, (l_wrist, l_shoulder))) else None
    right_wrist_shoulder_gap = abs(r_wrist["y"] - r_shoulder["y"]) if all(map(_visible, (r_wrist, r_shoulder))) else None

    hip_line_deviation = None
    if all(map(_visible, (l_shoulder, l_hip, l_ankle))):
        straight = angle_between(l_shoulder, l_hip, l_ankle)
        hip_line_deviation = abs(180 - straight)

    return {
        "left_knee": left_knee, "right_knee": right_knee,
        "left_elbow": left_elbow, "right_elbow": right_elbow,
        "left_elbow_shoulder_hip": left_esh, "right_elbow_shoulder_hip": right_esh,
        "wrist_balance": wrist_balance, "hip_line_deviation": hip_line_deviation,
        "left_wrist_shoulder_gap": left_wrist_shoulder_gap, "right_wrist_shoulder_gap": right_wrist_shoulder_gap,
    }


def assess_form(angles: Dict[str, Optional[float]]) -> Dict[str, object]:
    knee_angles = [a for a in (angles["left_knee"], angles["right_knee"]) if a is not None]
    squat_depth_ok = len(knee_angles) > 0 and any(a <= SQUAT_DEPTH_THRESHOLD for a in knee_angles)

    arm_angles = [a for a in (angles["left_elbow_shoulder_hip"], angles["right_elbow_shoulder_hip"]) if a is not None]
    jumping_jack_ok = len(arm_angles) > 0 and all(a >= JUMPING_JACK_THRESHOLD for a in arm_angles)

    lateral_ok = angles["wrist_balance"] is None or angles["wrist_balance"] <= BALANCE_TOLERANCE

    tracked = sum([len(knee_angles) > 0, len(arm_angles) > 0, angles["wrist_balance"] is not None])
    passed = sum([
        len(knee_angles) > 0 and squat_depth_ok,
        len(arm_angles) > 0 and jumping_jack_ok,
        angles["wrist_balance"] is not None and lateral_ok,
    ])
    accuracy_score = 0 if tracked == 0 else round((passed / tracked) * 100)

    return {
        "squat_depth_ok": squat_depth_ok,
        "jumping_jack_ok": jumping_jack_ok,
        "lateral_balance_ok": lateral_ok,
        "accuracy_score": accuracy_score,
    }
