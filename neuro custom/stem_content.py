"""
stem_content.py — generates the physical-movement STEM puzzles and checks
answers. Everything here is plain Python: problem generation, the chemistry
equation atom-balance checker, and grading. The browser side (static/js/
stem-puzzles.js) only turns body position into a selected answer/coefficient
— it never decides whether an answer is correct.
"""

from __future__ import annotations

import random
import re
from typing import Any, Dict, List, Optional

# ---- math: kinesthetic "move to the right zone" puzzles -----------------------

def generate_math_problem(difficulty: str = "easy") -> Dict[str, Any]:
    op = random.choice(["+", "-", "x"])
    if difficulty == "easy":
        a, b = random.randint(1, 12), random.randint(1, 12)
    else:
        a, b = random.randint(5, 20), random.randint(2, 12)

    if op == "+":
        answer = a + b
    elif op == "-":
        a, b = max(a, b), min(a, b)  # avoid negative results for young kids
        answer = a - b
    else:
        answer = a * b

    # Build 2 plausible-but-wrong distractors near the true answer.
    distractors = set()
    while len(distractors) < 2:
        offset = random.choice([-3, -2, -1, 1, 2, 3])
        candidate = answer + offset
        if candidate != answer and candidate >= 0:
            distractors.add(candidate)

    choices = [answer] + list(distractors)
    random.shuffle(choices)
    correct_index = choices.index(answer)

    return {
        "subject": "math",
        "question": f"{a} {op} {b} = ?",
        "choices": [str(c) for c in choices],
        "correct_index": correct_index,
    }


# ---- agriculture: kinesthetic crop & farming knowledge puzzles ------------------

# Tagged by topic so each STEM Zone card (see catalog.py) can pull from its
# own slice of the bank while still sharing one move-select mechanic.
AGRICULTURE_BANK: List[Dict[str, Any]] = [
    {
        "topic": "crop-id",
        "question": "Which crop is a root vegetable?",
        "choices": ["Carrot", "Sunflower", "Wheat"],
        "correct_index": 0,
    },
    {
        "topic": "crop-id",
        "question": "Which of these grows on a vine?",
        "choices": ["Rice", "Grapes", "Corn"],
        "correct_index": 1,
    },
    {
        "topic": "crop-disease",
        "question": "Yellow, curling leaves with sticky residue often signal...",
        "choices": ["Aphid infestation", "Too much sunlight", "Overwatering only"],
        "correct_index": 0,
    },
    {
        "topic": "crop-disease",
        "question": "White powdery spots on leaves are a sign of...",
        "choices": ["Powdery mildew", "Healthy growth", "Ripeness"],
        "correct_index": 0,
    },
    {
        "topic": "soil-nutrients",
        "question": "Which nutrient helps plants grow strong leaves and stems?",
        "choices": ["Nitrogen (N)", "Potassium (K)", "Phosphorus (P)"],
        "correct_index": 0,
    },
    {
        "topic": "soil-nutrients",
        "question": "Which nutrient helps roots and flowers develop?",
        "choices": ["Nitrogen (N)", "Phosphorus (P)", "Carbon (C)"],
        "correct_index": 1,
    },
    {
        "topic": "pests",
        "question": "Which of these is a BENEFICIAL insect for crops?",
        "choices": ["Ladybug", "Locust", "Aphid"],
        "correct_index": 0,
    },
    {
        "topic": "pests",
        "question": "Which insect is known for destroying large crop fields in swarms?",
        "choices": ["Ladybug", "Locust", "Bee"],
        "correct_index": 1,
    },
    {
        "topic": "seasons",
        "question": "Wheat is typically a ___ season crop (planted in cool weather).",
        "choices": ["Winter", "Summer", "There is no season for wheat"],
        "correct_index": 0,
    },
    {
        "topic": "seasons",
        "question": "Rice generally needs which condition to grow well?",
        "choices": ["Very dry soil", "Lots of standing water", "Frozen ground"],
        "correct_index": 1,
    },
    {
        "topic": "irrigation",
        "question": "Which irrigation method uses the LEAST water?",
        "choices": ["Flood irrigation", "Drip irrigation", "Sprinklers running all day"],
        "correct_index": 1,
    },
    {
        "topic": "irrigation",
        "question": "Watering plants in the middle of a hot, sunny afternoon is usually...",
        "choices": ["The best time", "Less efficient (more evaporates)", "Required every day"],
        "correct_index": 1,
    },
]

_TOPIC_LABELS = {
    "crop-id": "Crop Identification",
    "crop-disease": "Crop Diseases",
    "soil-nutrients": "Soil & Nutrients",
    "pests": "Pests vs. Beneficial Insects",
    "seasons": "Seasons & Planting",
    "irrigation": "Watering & Irrigation",
}


def generate_agriculture_problem(topic: str) -> Dict[str, Any]:
    pool = [q for q in AGRICULTURE_BANK if q["topic"] == topic] or AGRICULTURE_BANK
    picked = random.choice(pool)

    correct_choice = picked["choices"][picked["correct_index"]]
    choices = list(picked["choices"])
    random.shuffle(choices)
    correct_index = choices.index(correct_choice)

    return {
        "subject": "agriculture",
        "topic": topic,
        "topic_label": _TOPIC_LABELS.get(topic, topic.title()),
        "question": picked["question"],
        "choices": choices,
        "correct_index": correct_index,
    }


# ---- general science: kinesthetic knowledge quiz -------------------------------

SCIENCE_BANK: List[Dict[str, Any]] = [
    {"topic": "space", "question": "Which planet is known as the Red Planet?", "choices": ["Venus", "Mars", "Jupiter"], "correct_index": 1},
    {"topic": "space", "question": "What is at the center of our solar system?", "choices": ["The Moon", "Earth", "The Sun"], "correct_index": 2},
    {"topic": "space", "question": "Which of these is NOT a planet in our solar system?", "choices": ["Neptune", "Pluto", "Saturn"], "correct_index": 1},
    {"topic": "body", "question": "Which organ pumps blood around your body?", "choices": ["Lungs", "Heart", "Liver"], "correct_index": 1},
    {"topic": "body", "question": "Which of these helps you breathe?", "choices": ["Lungs", "Kidneys", "Stomach"], "correct_index": 0},
    {"topic": "body", "question": "About how many bones does an adult human have?", "choices": ["50", "206", "500"], "correct_index": 1},
    {"topic": "animals", "question": "Which animal is a mammal?", "choices": ["Shark", "Dolphin", "Octopus"], "correct_index": 1},
    {"topic": "animals", "question": "What do we call animals that only eat plants?", "choices": ["Carnivores", "Herbivores", "Omnivores"], "correct_index": 1},
    {"topic": "animals", "question": "Which of these animals can fly?", "choices": ["Penguin", "Bat", "Kangaroo"], "correct_index": 1},
    {"topic": "energy", "question": "Which of these is a renewable energy source?", "choices": ["Coal", "Solar power", "Natural gas"], "correct_index": 1},
    {"topic": "energy", "question": "Plants make their own food using sunlight in a process called...", "choices": ["Respiration", "Photosynthesis", "Digestion"], "correct_index": 1},
    {"topic": "energy", "question": "Which state of matter has a fixed shape AND fixed volume?", "choices": ["Gas", "Liquid", "Solid"], "correct_index": 2},
    {"topic": "weather", "question": "What causes thunder?", "choices": ["Rapidly heated air from lightning", "Wind hitting clouds", "The sun setting"], "correct_index": 0},
    {"topic": "weather", "question": "Water vapor cooling and turning into clouds is called...", "choices": ["Evaporation", "Condensation", "Precipitation"], "correct_index": 1},
    {"topic": "weather", "question": "Which season is usually the coldest?", "choices": ["Summer", "Winter", "Spring"], "correct_index": 1},
]

_SCIENCE_TOPIC_LABELS = {
    "space": "Space & Planets",
    "body": "The Human Body",
    "animals": "Animal Kingdom",
    "energy": "Energy & Matter",
    "weather": "Weather & Seasons",
}


def generate_science_problem(topic: str) -> Dict[str, Any]:
    pool = [q for q in SCIENCE_BANK if q["topic"] == topic] or SCIENCE_BANK
    picked = random.choice(pool)

    correct_choice = picked["choices"][picked["correct_index"]]
    choices = list(picked["choices"])
    random.shuffle(choices)
    correct_index = choices.index(correct_choice)

    return {
        "subject": "science",
        "topic": topic,
        "topic_label": _SCIENCE_TOPIC_LABELS.get(topic, topic.title()),
        "question": picked["question"],
        "choices": choices,
        "correct_index": correct_index,
    }


# ---- chemistry: kinesthetic equation-balancing puzzles -------------------------

CHEMISTRY_BANK: List[Dict[str, Any]] = [
    {"id": "water", "reactants": ["H2", "O2"], "products": ["H2O"], "name": "Forming Water", "hint": "Balance hydrogen and oxygen atoms."},
    {"id": "ammonia", "reactants": ["N2", "H2"], "products": ["NH3"], "name": "Making Ammonia", "hint": "Nitrogen fixation \u2014 balance N and H."},
    {"id": "rust", "reactants": ["Fe", "O2"], "products": ["Fe2O3"], "name": "Rusting Iron", "hint": "Balance iron and oxygen."},
    {"id": "combustion", "reactants": ["CH4", "O2"], "products": ["CO2", "H2O"], "name": "Burning Methane", "hint": "Balance carbon, hydrogen, and oxygen."},
    {"id": "salt", "reactants": ["Na", "Cl2"], "products": ["NaCl"], "name": "Making Table Salt", "hint": "Balance sodium and chlorine."},
    {"id": "magnesium_oxide", "reactants": ["Mg", "O2"], "products": ["MgO"], "name": "Burning Magnesium", "hint": "Balance magnesium and oxygen."},
]


def _parse_formula(formula: str) -> Dict[str, int]:
    """'H2O' -> {'H': 2, 'O': 1}. 'Fe2O3' -> {'Fe': 2, 'O': 3}."""
    atoms: Dict[str, int] = {}
    for element, count in re.findall(r"([A-Z][a-z]?)(\d*)", formula):
        if not element:
            continue
        atoms[element] = atoms.get(element, 0) + (int(count) if count else 1)
    return atoms


def get_chemistry_puzzle(puzzle_id: str) -> Optional[Dict[str, Any]]:
    puzzle = next((p for p in CHEMISTRY_BANK if p["id"] == puzzle_id), None)
    if not puzzle:
        return None
    return {
        **puzzle,
        "reactant_atoms": [_parse_formula(f) for f in puzzle["reactants"]],
        "product_atoms": [_parse_formula(f) for f in puzzle["products"]],
    }


def check_balance(puzzle_id: str, reactant_coeffs: List[int], product_coeffs: List[int]) -> Dict[str, Any]:
    """Generic atom-counting balance check \u2014 works for any formula in the
    bank without hardcoding a single 'correct' coefficient set."""
    puzzle = next((p for p in CHEMISTRY_BANK if p["id"] == puzzle_id), None)
    if not puzzle:
        return {"balanced": False, "error": "Unknown puzzle."}

    if len(reactant_coeffs) != len(puzzle["reactants"]) or len(product_coeffs) != len(puzzle["products"]):
        return {"balanced": False, "error": "Coefficient count mismatch."}

    if any(c < 1 for c in reactant_coeffs + product_coeffs):
        return {"balanced": False, "error": "Coefficients must be at least 1."}

    left_totals: Dict[str, int] = {}
    for formula, coeff in zip(puzzle["reactants"], reactant_coeffs):
        for element, count in _parse_formula(formula).items():
            left_totals[element] = left_totals.get(element, 0) + count * coeff

    right_totals: Dict[str, int] = {}
    for formula, coeff in zip(puzzle["products"], product_coeffs):
        for element, count in _parse_formula(formula).items():
            right_totals[element] = right_totals.get(element, 0) + count * coeff

    balanced = left_totals == right_totals
    return {"balanced": balanced, "left_totals": left_totals, "right_totals": right_totals}
