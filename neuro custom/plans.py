"""
plans.py — builds the "Daily Plan" checklist for kids and adults.

Kept deliberately simple (fixed rotation keyed off the day of the year)
rather than a scheduling engine, so the plan changes day to day without
needing any ML or external data.
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List

from catalog import ADULT_EXERCISES, KIDS_GAMES


def _rotate(items: List[Dict[str, Any]], count: int) -> List[Dict[str, Any]]:
    day_index = date.today().timetuple().tm_yday
    if not items:
        return []
    rotated = items[day_index % len(items):] + items[: day_index % len(items)]
    return rotated[:count]


def get_kids_daily_plan() -> List[Dict[str, Any]]:
    picks = _rotate(KIDS_GAMES, 3)
    plan = []
    for i, game in enumerate(picks):
        plan.append(
            {
                "id": f"kid-{game['id']}",
                "title": f"Play {game['name']}",
                "detail": f"{game['tagline']} Goal: catch 10 in one session.",
                "emoji": game["emoji"],
                "link": f"/kids/play/{game['id']}",
                "xp": game.get("xp_per_catch", 10) * 10,
            }
        )
    plan.append(
        {
            "id": "kid-buddy-checkin",
            "title": "Chat with Pulse Buddy",
            "detail": "Tell Pulse Buddy how today's session felt!",
            "emoji": "🤖",
            "link": "/kids/buddy",
            "xp": 10,
        }
    )
    return plan


def get_adult_daily_plan() -> List[Dict[str, Any]]:
    picks = _rotate(ADULT_EXERCISES, 4)
    plan = []
    for ex in picks:
        if ex["id"] == "plank-hold":
            target = "Hold for 45 seconds"
        else:
            target = "3 sets x 12 reps"
        plan.append(
            {
                "id": f"adult-{ex['id']}",
                "title": ex["name"],
                "detail": f"{target}. {ex['tagline']}",
                "emoji": ex["emoji"],
                "link": f"/adult/exercise/{ex['id']}",
                "xp": ex.get("xp_per_rep", ex.get("xp_per_second", 1)) * 12,
            }
        )
    return plan
