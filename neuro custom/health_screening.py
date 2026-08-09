"""
health_screening.py — pre-activity safety notices based on a user's
self-reported health conditions.

Important framing, stated plainly: this is general safety education, not
medical advice, a diagnosis, or a clearance to exercise. Neuro-Pulse is not
a medical device. Every warning this module produces ends by pointing the
person to a real healthcare professional, and none of them tell a user
they definitely can or cannot safely do an activity — that call belongs to
the user and their doctor, not this app. Keep every new entry in that
same register: general, cautious, and deferential to professional advice.
"""

from __future__ import annotations

from typing import Any, Dict, List

# Self-reported, optional, editable any time on the Health Profile page.
CONDITIONS: List[Dict[str, str]] = [
    {"id": "diabetes", "label": "Diabetes", "emoji": "🩸"},
    {"id": "anemia", "label": "Anemia", "emoji": "🫀"},
    {"id": "asthma", "label": "Asthma / breathing condition", "emoji": "🌬️"},
    {"id": "heart_condition", "label": "Heart condition", "emoji": "❤️"},
    {"id": "high_blood_pressure", "label": "High blood pressure", "emoji": "📈"},
    {"id": "joint_issues", "label": "Joint, knee, or back issues", "emoji": "🦵"},
    {"id": "pregnancy", "label": "Currently pregnant", "emoji": "🤰"},
    {"id": "recent_injury", "label": "Recent injury or surgery", "emoji": "🩹"},
    {"id": "epilepsy", "label": "Epilepsy / seizure disorder", "emoji": "🧠"},
    {"id": "dizziness", "label": "Frequent dizziness / balance issues", "emoji": "💫"},
]

_CONDITION_LABELS = {c["id"]: c["label"] for c in CONDITIONS}

# General notes shown when a condition is relevant to a HIGH-intensity
# activity (explosive movement, sustained cardio, rapid direction changes).
_HIGH_INTENSITY_NOTES: Dict[str, str] = {
    "diabetes": "Monitor your blood sugar before and after, and keep a snack nearby — stop if you feel shaky, dizzy, or unusually weak.",
    "anemia": "Fast or jumping movements can bring on light-headedness — pace yourself, and sit down right away if you feel dizzy.",
    "asthma": "Have any prescribed inhaler within reach, and ease in with a slower warm-up before high-intensity moves.",
    "heart_condition": "High-intensity or explosive movement can raise heart rate quickly — please get clearance from your doctor before this kind of activity.",
    "high_blood_pressure": "Sudden explosive effort can spike blood pressure — consider a gentler warm-up and stop if you feel unusual pressure or headache.",
    "joint_issues": "Jumping and rapid direction changes load joints hard — consider a lower-impact alternative or check with a physical therapist first.",
    "pregnancy": "High-intensity or jumping exercise isn't appropriate for every stage of pregnancy — please check with your doctor before doing this one.",
    "recent_injury": "Give a recent injury time to heal — check with whoever treated you before resuming higher-intensity movement.",
    "epilepsy": "Flashing/rapid visual patterns and sudden exertion can be individual triggers for some people — check with your doctor about specific precautions.",
    "dizziness": "Movements involving jumping, ducking, or fast turns can worsen balance issues — go at your own pace and stop if you feel unsteady.",
}

# General notes for LOW-intensity or hold/balance-based activities (plank,
# balance games, slower STEM movement puzzles).
_LOW_INTENSITY_NOTES: Dict[str, str] = {
    "heart_condition": "Even low-intensity holds raise heart rate somewhat — if you notice chest discomfort or unusual shortness of breath, stop and rest.",
    "pregnancy": "Core/plank-style holds may need modification depending on your stage of pregnancy — check with your doctor for guidance.",
    "dizziness": "Balance-based holds can be harder with dizziness — keep something stable nearby to hold onto if needed.",
    "joint_issues": "Sustained holds can still stress a joint — ease out of the position if you feel sharp (not just tired) pain.",
}

# Which conditions call for the high-intensity note set, per activity. Every
# activity not listed here defaults to "low intensity" notes only.
_HIGH_INTENSITY_ACTIVITIES = {
    "squat", "jumping-jack", "push-up", "pull-up", "lunge", "lateral-raise",  # adult exercises
    "star-catcher", "balloon-pop", "dodge-the-blob", "bubble-jump",           # kids games (jump/reach heavy)
}


def get_warnings_for_activity(condition_ids: set, activity_id: str) -> List[Dict[str, str]]:
    """Returns [{condition, label, note}] for any condition the user has
    flagged that's relevant to this specific activity."""
    if not condition_ids:
        return []

    notes = _HIGH_INTENSITY_NOTES if activity_id in _HIGH_INTENSITY_ACTIVITIES else _LOW_INTENSITY_NOTES
    warnings = []
    for cid in condition_ids:
        note = notes.get(cid)
        if note:
            warnings.append({"condition": cid, "label": _CONDITION_LABELS.get(cid, cid), "note": note})
    return warnings


GENERAL_DISCLAIMER = (
    "Neuro-Pulse is not a medical device and does not provide medical advice. "
    "These notices are general safety information based on conditions you've "
    "self-reported — always consult a qualified healthcare professional before "
    "starting a new exercise routine, especially with an existing health condition."
)
