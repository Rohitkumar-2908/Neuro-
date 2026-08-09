"""
chatbot.py — "Pulse Buddy", the kid-facing AI companion.

This ships as a small, transparent rule-based responder — keyword matching
plus a friendly fallback — rather than a real LLM, because this project has
no API key configured and a kid-facing chatbot needs predictable, always-safe
output more than it needs open-ended generation.

To upgrade to a real LLM later: keep `PulseBuddy.reply()`'s signature the
same and swap its body for a call to your provider of choice, with a system
prompt that keeps the same tone rules enforced below (short, kind, simple
language, always encouraging, redirects anything off-topic back to
movement/games). That keeps every call site (`app.py`'s /api/chat route)
unchanged.
"""

from __future__ import annotations

import random
import re
from typing import Dict, List, Tuple

from catalog import ADULT_EXERCISES, KIDS_GAMES, MOTIVATIONAL_LINES

_GREETING = [
    "Hi there! I'm Pulse Buddy 🤖 What are we playing today?",
    "Hey hey! Ready to move and have fun?",
    "Hello, superstar! What's up?",
]

_HOW_ARE_YOU = [
    "I'm buzzing with energy! ⚡ How about you?",
    "Feeling great and ready to cheer you on!",
]

_TIRED = [
    "Resting is part of being strong too! Take a water break, then come back whenever you're ready. 💧",
    "It's okay to feel tired — even superheroes rest! Maybe try a gentler game like Rainbow Trail?",
]

_SAD_OR_FRUSTRATED = [
    "Aw, I'm sorry you're feeling that way. You're doing great just by showing up today. 💜",
    "That's okay — everyone has tricky days. Want to try an easy game to feel better?",
]

_PRAISE_FOR_BUDDY = [
    "Aww, thank you! You're pretty awesome yourself! 🌟",
    "That made my circuits happy! You're the real star here.",
]

_WHAT_GAME = [
    "How about {game}? {tagline}",
    "Ooh, try {game}! {tagline}",
]

_HOW_TO_SQUAT = (
    "A squat is easy! Stand with feet apart, then bend your knees like you're "
    "sitting in an invisible chair, then stand back up. Try it with me!"
)

_FALLBACK = [
    "That's interesting! Want to pick a game and get moving?",
    "I love chatting, but I love watching you move even more! Ready to play?",
    "Hmm, tell me more — or should we go catch some stars? ⭐",
]

# Very small, deliberately conservative safety filter: if a message looks
# like it's asking about anything outside kid-appropriate topics, Pulse Buddy
# steers back to encouragement rather than attempting to answer.
_OFF_TOPIC_REDIRECT = (
    "Let's keep chatting about games and moving your body — that's what I'm best at! "
    "What should we play next?"
)

_UNSAFE_PATTERNS = [
    r"\baddress\b", r"\bphone number\b", r"\bpassword\b", r"\bmeet up\b", r"\bwhere do you live\b",
]


class PulseBuddy:
    def __init__(self) -> None:
        self._rules: List[Tuple[re.Pattern, callable]] = [
            (re.compile(r"\b(hi|hello|hey|yo)\b", re.I), lambda _m: random.choice(_GREETING)),
            (re.compile(r"how are you", re.I), lambda _m: random.choice(_HOW_ARE_YOU)),
            (re.compile(r"\b(tired|sleepy|exhausted)\b", re.I), lambda _m: random.choice(_TIRED)),
            (re.compile(r"\b(sad|upset|frustrated|angry|mad)\b", re.I), lambda _m: random.choice(_SAD_OR_FRUSTRATED)),
            (re.compile(r"\b(you'?re|ur) (the best|awesome|cool|great)\b", re.I), lambda _m: random.choice(_PRAISE_FOR_BUDDY)),
            (re.compile(r"\bsquat\b", re.I), lambda _m: _HOW_TO_SQUAT),
            (re.compile(r"what (game|should i play)", re.I), self._suggest_game),
            (re.compile(r"\bexercise\b|\bworkout\b", re.I), self._suggest_exercise),
        ]

    def _suggest_game(self, _match: re.Match) -> str:
        game = random.choice(KIDS_GAMES)
        template = random.choice(_WHAT_GAME)
        return template.format(game=game["name"], tagline=game["tagline"])

    def _suggest_exercise(self, _match: re.Match) -> str:
        ex = random.choice(ADULT_EXERCISES)
        return f"If a grown-up is playing too, {ex['name']} is a great pick: {ex['tagline']}"

    def _is_unsafe(self, message: str) -> bool:
        return any(re.search(p, message, re.I) for p in _UNSAFE_PATTERNS)

    def reply(self, message: str) -> str:
        message = (message or "").strip()
        if not message:
            return random.choice(_GREETING)
        if self._is_unsafe(message):
            return _OFF_TOPIC_REDIRECT
        for pattern, handler in self._rules:
            if pattern.search(message):
                return handler(pattern.search(message))
        return random.choice(_FALLBACK)


pulse_buddy = PulseBuddy()


# ---------------------------------------------------------------------------
# CoachBot — the adult-facing counterpart, used by the AI Assistant page.
# Same design philosophy as PulseBuddy: transparent rule-based responses,
# not a real LLM, so behavior stays predictable and always-safe. The one
# rule worth calling out is _PAIN_REDIRECT — any mention of pain or injury
# gets steered toward stopping and seeking real medical advice, never toward
# "push through it" style encouragement.
# ---------------------------------------------------------------------------

_COACH_GREETING = [
    "Hey! I'm your Neuro-Pulse coach. What are we working on today?",
    "Welcome back — ready for a session?",
    "Hi! Ask me about form, exercises, or just say what's on your mind.",
]

_COACH_HOW_ARE_YOU = [
    "Doing great and ready to help you train smart. How about you?",
    "All systems go! What's the plan today?",
]

_COACH_TIRED = [
    "Rest is part of training too — recovery is where the actual adaptation happens. Consider a lighter session or a rest day.",
    "If you're running on empty, today might be a good day for mobility work or a walk instead of an intense session.",
]

_PAIN_REDIRECT = (
    "If something actually hurts (not just normal muscle fatigue), please stop and don't push through it. "
    "Sharp, joint, or lasting pain is worth getting checked out by a doctor or physical therapist before you continue training that area."
)

_COACH_FALLBACK = [
    "Good question — want me to suggest an exercise, or talk through your form on one?",
    "Tell me more, or ask me about squats, push-ups, pull-ups, or any exercise in the Fitness Zone.",
    "I'm best at exercise form, safety, and motivation — what do you need?",
]

_UNSAFE_PATTERNS_ADULT = [
    r"\baddress\b", r"\bphone number\b", r"\bpassword\b", r"\bcredit card\b", r"\bssn\b",
]


class CoachBot:
    def __init__(self) -> None:
        self._exercise_lookup = {e["id"].replace("-", " "): e for e in ADULT_EXERCISES}
        self._exercise_lookup.update({e["name"].lower(): e for e in ADULT_EXERCISES})
        self._rules: List[Tuple[re.Pattern, callable]] = [
            (re.compile(r"\b(hi|hello|hey|yo)\b", re.I), lambda _m: random.choice(_COACH_GREETING)),
            (re.compile(r"how are you", re.I), lambda _m: random.choice(_COACH_HOW_ARE_YOU)),
            (re.compile(r"\b(tired|exhausted|sore|fatigued)\b", re.I), lambda _m: random.choice(_COACH_TIRED)),
            (re.compile(r"\b(hurt|hurts|pain|injur\w*)\b", re.I), lambda _m: _PAIN_REDIRECT),
            (re.compile(r"what (exercise|should i do|should i train)", re.I), self._suggest_exercise),
            (re.compile(r"\bform\b|\btip\b|how do i", re.I), self._form_tip),
            (re.compile(r"\bmotivat", re.I), self._motivate),
        ]

    def _suggest_exercise(self, _match: re.Match) -> str:
        ex = random.choice(ADULT_EXERCISES)
        return f"Try {ex['name']}: {ex['tagline']} Tip: {random.choice(ex.get('tutorial_tips', ['Focus on controlled form.']))}"

    def _form_tip(self, _match: re.Match) -> str:
        for name, ex in self._exercise_lookup.items():
            if name in (_match.string or "").lower():
                tips = ex.get("tutorial_tips") or []
                if tips:
                    return f"For {ex['name']}: {random.choice(tips)}"
        return "Which exercise? Try asking 'form tip for squat' or check the Tutorial Mode on any Fitness Zone page for a full walkthrough."

    def _motivate(self, _match: re.Match) -> str:
        return random.choice(MOTIVATIONAL_LINES)

    def _is_unsafe(self, message: str) -> bool:
        return any(re.search(p, message, re.I) for p in _UNSAFE_PATTERNS_ADULT)

    def reply(self, message: str) -> str:
        message = (message or "").strip()
        if not message:
            return random.choice(_COACH_GREETING)
        if self._is_unsafe(message):
            return "Let's keep this focused on training and health — what would you like coaching on?"
        for pattern, handler in self._rules:
            match = pattern.search(message)
            if match:
                return handler(match)
        return random.choice(_COACH_FALLBACK)


coach_bot = CoachBot()
