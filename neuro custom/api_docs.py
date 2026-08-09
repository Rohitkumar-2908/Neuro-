"""
api_docs.py — a self-documenting backend explorer at /api/docs.

This isn't a FastAPI/Swagger auto-schema — it's plain Python: a hand-
written registry of what each route does, cross-checked against Flask's
actual url_map so the docs page can flag anything registered that this
file forgot to document (and vice versa). The goal is exactly what was
asked for: opening /api/docs shows you everything the backend can do,
instead of a blank page or a cryptic 405.
"""

from __future__ import annotations

from typing import Any, Dict, List

# Manually maintained — path -> details. Kept separate from app.py so the
# route table stays easy to scan without wading through view function code.
ROUTE_DOCS: Dict[str, Dict[str, Any]] = {
    "/": {"methods": ["GET"], "auth": False, "description": "Redirects to /dashboard if logged in, else /login."},
    "/login": {"methods": ["GET", "POST"], "auth": False, "description": "Login page / form submission."},
    "/register": {"methods": ["GET", "POST"], "auth": False, "description": "Registration page / form submission (kid or adult profile)."},
    "/logout": {"methods": ["GET"], "auth": True, "description": "Clears the session and logs out."},
    "/dashboard": {"methods": ["GET"], "auth": True, "description": "Main hub: XP, streak, today's plan, quick links, continue-where-you-left-off."},
    "/health-profile": {"methods": ["GET", "POST"], "auth": True, "description": "View/edit self-reported health conditions used for exercise safety notices."},
    "/kids": {"methods": ["GET"], "auth": True, "description": "Kids Zone home — lists all 6 games."},
    "/kids/play/<game_id>": {"methods": ["GET"], "auth": True, "description": "Play a specific kids game (camera required)."},
    "/kids/plan": {"methods": ["GET"], "auth": True, "description": "Today's kids daily plan checklist."},
    "/kids/buddy": {"methods": ["GET"], "auth": True, "description": "Full-page Pulse Buddy chat."},
    "/kids/stem": {"methods": ["GET"], "auth": True, "description": "STEM Zone home — math, chemistry, agriculture puzzles."},
    "/kids/stem/play/<puzzle_id>": {"methods": ["GET"], "auth": True, "description": "Play a specific STEM puzzle; generates a fresh problem server-side."},
    "/adult": {"methods": ["GET"], "auth": True, "description": "Fitness Zone home — lists all 7 exercises."},
    "/adult/exercise/<exercise_id>": {"methods": ["GET"], "auth": True, "description": "Track a specific exercise (camera required); shows health warnings if relevant."},
    "/adult/plan": {"methods": ["GET"], "auth": True, "description": "Today's adult daily plan checklist."},
    "/growth": {"methods": ["GET"], "auth": True, "description": "Biomechanics dashboard: trend charts, injury-risk flags, talent flags."},
    "/video_feed": {"methods": ["GET"], "auth": True, "description": "MJPEG stream of the server-side webcam with the skeleton overlay baked in."},
    "/api/camera/start": {"methods": ["POST"], "auth": True, "description": "Starts (or joins) the shared server-side camera worker.", "rate_limited": "10/30s"},
    "/api/camera/stop": {"methods": ["POST"], "auth": True, "description": "Releases this page's hold on the camera; stops it once nobody needs it."},
    "/api/pose-data": {"methods": ["GET"], "auth": True, "description": "Polls the latest landmarks/angles/form/fps from the camera worker as JSON.", "rate_limited": "none (GET, polled ~15/s client-side)"},
    "/api/log-activity": {"methods": ["POST"], "auth": True, "description": "Logs a completed game/exercise/puzzle session (XP, reps, accuracy, biomechanics).", "rate_limited": "30/60s"},
    "/api/plan/toggle": {"methods": ["POST"], "auth": True, "description": "Marks a daily plan item done/not-done for today."},
    "/api/chat": {"methods": ["POST"], "auth": True, "description": "Sends a message to Pulse Buddy, returns its reply.", "rate_limited": "20/60s"},
    "/api/stem/verify": {"methods": ["POST"], "auth": True, "description": "Grades a STEM puzzle answer server-side (math index or chemistry balance check)."},
    "/api/theme/toggle": {"methods": ["POST"], "auth": True, "description": "Switches the user's light/dark color scheme and persists it."},
    "/api/docs": {"methods": ["GET"], "auth": False, "description": "This page."},
}


def build_route_table(app) -> List[Dict[str, Any]]:
    """Cross-references ROUTE_DOCS against the live Flask url_map so
    undocumented or stale entries are visible instead of silently wrong."""
    live_rules = {}
    for rule in app.url_map.iter_rules():
        if rule.rule.startswith("/static"):
            continue
        live_rules.setdefault(rule.rule, set()).update(rule.methods - {"HEAD", "OPTIONS"})

    rows = []
    for path in sorted(set(ROUTE_DOCS) | set(live_rules)):
        doc = ROUTE_DOCS.get(path, {})
        rows.append(
            {
                "path": path,
                "methods": doc.get("methods", sorted(live_rules.get(path, []))),
                "auth": doc.get("auth", None),
                "description": doc.get("description", "⚠️ Undocumented — add an entry to api_docs.ROUTE_DOCS."),
                "rate_limited": doc.get("rate_limited"),
                "registered": path in live_rules,
            }
        )
    return rows
