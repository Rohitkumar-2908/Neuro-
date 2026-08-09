"""
biomechanics.py — turns raw per-session biomechanical readings into three
things a person can actually use: a growth trend per metric, a short list
of injury-risk flags, and a short list of talent flags.

Important framing: every rule here is a simple, transparent heuristic over
webcam-estimated joint angles — not a clinical or diagnostic measurement,
and not a talent-scouting evaluation. Every flag this module returns is
phrased as "consider talking to a professional," never as a diagnosis or
a guarantee. Treat this module as a triage nudge, not an authority.
"""

from __future__ import annotations

import statistics
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import db

# ---- thresholds (documented so they're easy to retune) -----------------------

ASYMMETRY_RISK_PCT = 15.0          # symmetry_score below this (%) flags a risk, sustained
ASYMMETRY_MIN_SESSIONS = 3          # ...across at least this many recent sessions
SHALLOW_SQUAT_ANGLE = 130.0         # knee_min_angle above this = consistently shallow depth
HIP_MISALIGNMENT_DEG = 20.0         # plank hip deviation above this, sustained, flags core-control risk

ELITE_REACTION_MS = 280.0           # reaction time under this = fast-reflex flag
ELITE_JUMP_INDEX = 18.0             # jump explosion index above this = explosive-power flag
CONSISTENT_ACCURACY_PCT = 85.0      # sustained accuracy above this = technical-control flag
CONSISTENCY_MIN_SESSIONS = 4


@dataclass
class MetricPoint:
    date: str
    value: float


@dataclass
class Flag:
    level: str  # "info" | "watch" | "talent"
    title: str
    detail: str
    suggestion: str


def _numeric(rows: List, field: str) -> List[float]:
    return [r[field] for r in rows if r[field] is not None]


def get_growth_trend(user_id: int, metric: str, limit: int = 30) -> List[MetricPoint]:
    """Returns a chronological (date, value) series for one metric, ready to
    hand straight to charts.sparkline_svg()."""
    rows = db.get_biomechanics_history(user_id, limit=limit)
    points = [MetricPoint(date=r["logged_on"], value=r[metric]) for r in rows if r[metric] is not None]
    return points


def _trend_direction(points: List[MetricPoint], higher_is_better: bool) -> Optional[str]:
    if len(points) < 3:
        return None
    first_half = statistics.mean(p.value for p in points[: len(points) // 2])
    second_half = statistics.mean(p.value for p in points[len(points) // 2 :])
    delta = second_half - first_half
    if abs(delta) < 1e-6:
        return "flat"
    improved = delta > 0 if higher_is_better else delta < 0
    return "up" if improved else "down"


def get_growth_summary(user_id: int) -> Dict[str, Any]:
    """High-level 'is this person trending better' snapshot per tracked metric."""
    metrics = {
        "reaction_ms": ("Reaction Time", False, "ms"),
        "jump_explosion_index": ("Jump Explosion Index", True, ""),
        "symmetry_score": ("Posture Symmetry", True, "%"),
        "accuracy": ("Form Accuracy", True, "%"),
        "hip_alignment_score": ("Plank Alignment", True, "%"),
    }
    summary = {}
    for key, (label, higher_is_better, unit) in metrics.items():
        points = get_growth_trend(user_id, key)
        if not points:
            continue
        direction = _trend_direction(points, higher_is_better)
        summary[key] = {
            "label": label,
            "unit": unit,
            "points": points,
            "latest": points[-1].value,
            "direction": direction,
            "session_count": len(points),
        }
    return summary


def assess_injury_risk(user_id: int) -> List[Flag]:
    """Rule-based, deliberately conservative — flags patterns worth a human
    look, never a diagnosis."""
    recent = db.get_recent_biomechanics(user_id, limit=8)
    flags: List[Flag] = []
    if not recent:
        return flags

    symmetry_vals = _numeric(recent, "symmetry_score")
    if len(symmetry_vals) >= ASYMMETRY_MIN_SESSIONS:
        low_sessions = [v for v in symmetry_vals if v < (100 - ASYMMETRY_RISK_PCT)]
        if len(low_sessions) >= ASYMMETRY_MIN_SESSIONS:
            flags.append(
                Flag(
                    level="watch",
                    title="Recurring left/right asymmetry",
                    detail=(
                        f"Posture symmetry dipped below {100 - ASYMMETRY_RISK_PCT:.0f}% in "
                        f"{len(low_sessions)} of your last {len(symmetry_vals)} tracked sessions."
                    ),
                    suggestion="Consider a form check with a coach or physical therapist — sustained asymmetry is worth a second look.",
                )
            )

    knee_vals = _numeric(recent, "knee_min_angle")
    if len(knee_vals) >= ASYMMETRY_MIN_SESSIONS:
        shallow_sessions = [v for v in knee_vals if v > SHALLOW_SQUAT_ANGLE]
        if len(shallow_sessions) >= ASYMMETRY_MIN_SESSIONS:
            flags.append(
                Flag(
                    level="watch",
                    title="Consistently shallow squat depth",
                    detail=f"Your deepest knee bend stayed above {SHALLOW_SQUAT_ANGLE:.0f}° across recent sessions.",
                    suggestion="This is often mobility-related. A physical therapist or trainer can check hip/ankle mobility.",
                )
            )

    hip_vals = _numeric(recent, "hip_alignment_score")
    if len(hip_vals) >= ASYMMETRY_MIN_SESSIONS:
        misaligned = [v for v in hip_vals if v < (100 - HIP_MISALIGNMENT_DEG)]
        if len(misaligned) >= ASYMMETRY_MIN_SESSIONS:
            flags.append(
                Flag(
                    level="watch",
                    title="Core stability during planks",
                    detail="Hip alignment has been drifting from a straight line in recent plank holds.",
                    suggestion="Sagging or piking hips under fatigue is common — core-focused physical therapy exercises can help.",
                )
            )

    return flags


def assess_talent_flags(user_id: int) -> List[Flag]:
    """Rule-based flags for standout metrics — informational encouragement,
    not a scouting evaluation."""
    recent = db.get_recent_biomechanics(user_id, limit=10)
    flags: List[Flag] = []
    if not recent:
        return flags

    reaction_vals = _numeric(recent, "reaction_ms")
    if reaction_vals and statistics.mean(reaction_vals) < ELITE_REACTION_MS:
        flags.append(
            Flag(
                level="talent",
                title="Fast reflexes",
                detail=f"Average reaction time of {statistics.mean(reaction_vals):.0f}ms is well above average.",
                suggestion="Reflex speed like this is notable in reaction-based sports — worth mentioning to a coach.",
            )
        )

    jump_vals = _numeric(recent, "jump_explosion_index")
    if jump_vals and statistics.mean(jump_vals) > ELITE_JUMP_INDEX:
        flags.append(
            Flag(
                level="talent",
                title="Explosive jump power",
                detail=f"Jump explosion index averaging {statistics.mean(jump_vals):.1f} stands out.",
                suggestion="Strong vertical explosiveness is valued in basketball, volleyball, and track — a local sports academy could offer an assessment.",
            )
        )

    accuracy_vals = _numeric(recent, "accuracy")
    if len(accuracy_vals) >= CONSISTENCY_MIN_SESSIONS and statistics.mean(accuracy_vals) > CONSISTENT_ACCURACY_PCT:
        flags.append(
            Flag(
                level="talent",
                title="Strong technical control",
                detail=f"Form accuracy has averaged {statistics.mean(accuracy_vals):.0f}% across {len(accuracy_vals)} sessions.",
                suggestion="Consistent, controlled movement quality like this is a great foundation for structured athletic training.",
            )
        )

    return flags
