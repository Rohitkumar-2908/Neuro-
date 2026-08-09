"""
catalog.py — single source of truth for every playable activity.

Each entry drives three things at once: the picker cards on the kids/adult
home pages, the generic player page (`templates/kids/play.html` /
`templates/adult/exercise.html`), and the client-side JS rep/collision
engine (`static/js/kids-games.js` / `static/js/adult-exercises.js`), which
reads this same data serialized to JSON in the page.
"""

from __future__ import annotations

from typing import Any, Dict, List

# ---------------------------------------------------------------------------
# Kids games — 6 total. "pose" games use the webcam; others are lightweight
# canvas mini-games so kids still have variety on a shared computer without
# a working camera.
# ---------------------------------------------------------------------------
KIDS_GAMES: List[Dict[str, Any]] = [
    {
        "id": "star-catcher",
        "name": "Star Catcher",
        "emoji": "⭐",
        "tagline": "Reach, jump, and duck to grab glowing stars.",
        "mode": "pose",
        "mechanic": "reach",
        "color": "#A855F7",
        "xp_per_catch": 15,
    },
    {
        "id": "balloon-pop",
        "name": "Balloon Pop",
        "emoji": "🎈",
        "tagline": "Pop rising balloons before they float away.",
        "mode": "pose",
        "mechanic": "reach-up",
        "color": "#FB7185",
        "xp_per_catch": 12,
    },
    {
        "id": "dodge-the-blob",
        "name": "Dodge the Blob",
        "emoji": "🟢",
        "tagline": "Duck and lean side to side to dodge bouncy blobs.",
        "mode": "pose",
        "mechanic": "dodge",
        "color": "#10B981",
        "xp_per_catch": 14,
    },
    {
        "id": "rainbow-trail",
        "name": "Rainbow Trail",
        "emoji": "🌈",
        "tagline": "Paint a glowing rainbow trail by moving your hand.",
        "mode": "pose",
        "mechanic": "draw",
        "color": "#38BDF8",
        "xp_per_catch": 8,
    },
    {
        "id": "animal-mimic",
        "name": "Animal Mimic",
        "emoji": "🦩",
        "tagline": "Copy the animal pose on screen before time runs out.",
        "mode": "pose",
        "mechanic": "pose-match",
        "color": "#F59E0B",
        "xp_per_catch": 20,
    },
    {
        "id": "bubble-jump",
        "name": "Bubble Jump",
        "emoji": "🫧",
        "tagline": "Jump up to pop bubbles floating overhead.",
        "mode": "pose",
        "mechanic": "jump",
        "color": "#EC4899",
        "xp_per_catch": 16,
    },
]

# ---------------------------------------------------------------------------
# Adult exercises — 7 total. Each defines the joint-angle rule the client-side
# rep counter uses (mirrors src/lib/angles.py's approach exactly).
# ---------------------------------------------------------------------------
ADULT_EXERCISES: List[Dict[str, Any]] = [
    {
        "id": "squat",
        "name": "Squat",
        "emoji": "🏋️",
        "tagline": "Full-depth bodyweight squats.",
        "metric": "knee_angle",
        "down_threshold": 100,
        "up_threshold": 155,
        "camera_tip": "Stand side-on to the camera, full body in frame.",
        "color": "#10B981",
        "xp_per_rep": 10,
        "calories_per_rep": 0.32,
        "animation_type": "squat",
        "tutorial_steps": [
            "Stand with feet shoulder-width apart, toes slightly turned out.",
            "Brace your core, then push your hips back and bend your knees like sitting into a chair.",
            "Lower until your thighs are roughly parallel to the floor (or as deep as feels comfortable).",
            "Drive through your heels to stand back up, squeezing your glutes at the top.",
        ],
        "tutorial_tips": [
            "Keep your chest up and your weight in your heels, not your toes.",
            "Knees should track over your toes, not collapse inward.",
            "Don't round your lower back — a slight forward lean is normal.",
        ],
    },
    {
        "id": "jumping-jack",
        "name": "Jumping Jack",
        "emoji": "🤸",
        "tagline": "Classic arms-and-legs cardio jack.",
        "metric": "arm_extension",
        "down_threshold": 60,
        "up_threshold": 150,
        "camera_tip": "Face the camera straight on, step back for full range.",
        "color": "#38BDF8",
        "xp_per_rep": 8,
        "calories_per_rep": 0.25,
        "animation_type": "jumping_jack",
        "tutorial_steps": [
            "Start standing tall, feet together, arms at your sides.",
            "Jump your feet out wide while raising your arms overhead.",
            "Jump back to the start position, arms back down.",
            "Repeat at a steady, controlled rhythm.",
        ],
        "tutorial_tips": [
            "Land softly on the balls of your feet, not flat-footed.",
            "Keep a slight bend in your knees to protect your joints.",
            "Breathe rhythmically — don't hold your breath.",
        ],
    },
    {
        "id": "push-up",
        "name": "Push-Up",
        "emoji": "💪",
        "tagline": "Chest-to-floor push-ups, elbow-tracked.",
        "metric": "elbow_angle",
        "down_threshold": 95,
        "up_threshold": 160,
        "camera_tip": "Place the camera at floor level, side-on to your body.",
        "color": "#FB7185",
        "xp_per_rep": 12,
        "calories_per_rep": 0.29,
        "animation_type": "pushup",
        "tutorial_steps": [
            "Start in a plank position, hands slightly wider than shoulder-width.",
            "Keep your body in one straight line from head to heels.",
            "Bend your elbows to lower your chest toward the floor.",
            "Push back up to full arm extension without locking your elbows hard.",
        ],
        "tutorial_tips": [
            "Don't let your hips sag or pike up — think 'plank the whole time.'",
            "Elbows should angle back at roughly 45°, not flare straight out.",
            "If full push-ups are tough, try them from your knees first.",
        ],
    },
    {
        "id": "pull-up",
        "name": "Pull-Up",
        "emoji": "🧗",
        "tagline": "Chin-over-bar pull-ups, wrist-to-shoulder tracked.",
        "metric": "wrist_shoulder_gap",
        "down_threshold": 0.22,
        "up_threshold": 0.08,
        "camera_tip": "Camera facing you, bar and full arm span in frame.",
        "color": "#A855F7",
        "xp_per_rep": 18,
        "calories_per_rep": 0.4,
        "animation_type": "pullup",
        "tutorial_steps": [
            "Hang from the bar with hands slightly wider than shoulder-width, palms facing away.",
            "Start from a full hang with arms straight.",
            "Pull your chin up and over the bar, driving your elbows down and back.",
            "Lower yourself back to a full hang with control — don't just drop.",
        ],
        "tutorial_tips": [
            "Avoid kicking or swinging your legs to generate momentum.",
            "Squeeze your shoulder blades together as you pull.",
            "If a full pull-up is too hard, an assisted band or a slow negative (lowering only) builds the same muscles.",
        ],
    },
    {
        "id": "lunge",
        "name": "Lunge",
        "emoji": "🦵",
        "tagline": "Forward lunges, front-knee-tracked.",
        "metric": "knee_angle",
        "down_threshold": 100,
        "up_threshold": 160,
        "camera_tip": "Side-on to the camera, step forward into frame.",
        "color": "#F59E0B",
        "xp_per_rep": 11,
        "calories_per_rep": 0.3,
        "animation_type": "lunge",
        "tutorial_steps": [
            "Stand tall, feet hip-width apart.",
            "Step forward with one leg, lowering your hips until both knees are bent near 90°.",
            "Your front knee should stay above your ankle, not past your toes.",
            "Push back through your front heel to return to standing, then switch legs.",
        ],
        "tutorial_tips": [
            "Keep your torso upright — don't lean far forward.",
            "Your back knee should hover just above the floor, not slam down.",
            "Take a step long enough that your front shin stays roughly vertical.",
        ],
    },
    {
        "id": "lateral-raise",
        "name": "Lateral Raise",
        "emoji": "🙆",
        "tagline": "Arms out to shoulder height and back down.",
        "metric": "arm_extension",
        "down_threshold": 40,
        "up_threshold": 85,
        "camera_tip": "Face the camera, arms visible at your sides.",
        "color": "#22D3EE",
        "xp_per_rep": 7,
        "calories_per_rep": 0.18,
        "animation_type": "lateral_raise",
        "tutorial_steps": [
            "Stand tall, arms relaxed at your sides (optionally holding light weights).",
            "Raise both arms out to the sides until they reach shoulder height.",
            "Pause briefly at the top — arms should look like a horizontal line with your shoulders.",
            "Lower slowly back to the starting position.",
        ],
        "tutorial_tips": [
            "Keep a soft bend in your elbows throughout — don't lock them straight.",
            "Lead with your elbows, not your hands.",
            "Avoid using momentum or shrugging your shoulders up to your ears.",
        ],
    },
    {
        "id": "plank-hold",
        "name": "Plank Hold",
        "emoji": "🧘",
        "tagline": "Hold a straight-line plank — timed, not counted.",
        "metric": "hold_timer",
        "hip_alignment_threshold": 18,
        "camera_tip": "Side-on to the camera, full body visible.",
        "color": "#84CC16",
        "xp_per_second": 1,
        "calories_per_second": 0.045,
        "animation_type": "plank",
        "tutorial_steps": [
            "Rest on your forearms and toes, elbows directly under your shoulders.",
            "Squeeze your core and glutes so your body forms one straight line.",
            "Keep your neck neutral — look at a spot just in front of your hands.",
            "Hold the position, breathing steadily, for your target time.",
        ],
        "tutorial_tips": [
            "Don't let your hips sag toward the floor or pike up toward the ceiling.",
            "If your lower back aches, your hips are probably sagging — reset and re-brace.",
            "Quality over duration: a shorter, perfectly straight plank beats a longer sagging one.",
        ],
    },
]

MOTIVATIONAL_LINES = [
    "Every rep counts — you're building the you of tomorrow.",
    "Strong doesn't happen overnight. It happens rep by rep.",
    "You showed up. That's already a win.",
    "Push through — your future self is cheering you on.",
    "Progress, not perfection. Keep moving.",
    "Your only competition is who you were yesterday.",
    "Feel that burn? That's growth happening.",
    "Small steps, done daily, beat big plans done never.",
    "Breathe. Reset. Go again.",
    "You're stronger than the excuse to stop.",
]

KID_ENCOURAGEMENT_LINES = [
    "Wow, look at you go! ⭐",
    "You're a superstar today!",
    "Keep it up, champion!",
    "That was awesome!",
    "You're getting stronger every day!",
    "High five! 🖐️ Great job!",
]


def get_kid_game(game_id: str) -> Dict[str, Any] | None:
    return next((g for g in KIDS_GAMES if g["id"] == game_id), None)


def get_adult_exercise(exercise_id: str) -> Dict[str, Any] | None:
    return next((e for e in ADULT_EXERCISES if e["id"] == exercise_id), None)


# ---------------------------------------------------------------------------
# Kinesthetic STEM puzzles — physical movement solves the problem instead of
# a keyboard/mouse. One math card (fresh problem generated per play) plus one
# card per chemistry equation in stem_content.CHEMISTRY_BANK.
# ---------------------------------------------------------------------------
STEM_PUZZLES: List[Dict[str, Any]] = [
    {
        "id": "math-jump",
        "name": "Math Jump",
        "emoji": "\U0001F522",
        "tagline": "Move left, center, or right to pick the correct answer.",
        "subject": "math",
        "mechanic": "move-select",
        "color": "#38BDF8",
        "xp_per_solve": 18,
    },
    {
        "id": "chem-water",
        "name": "Forming Water",
        "emoji": "\U0001F4A7",
        "tagline": "Raise your arms to add coefficients until the equation balances.",
        "subject": "chemistry",
        "mechanic": "balance-equation",
        "chem_id": "water",
        "color": "#22D3EE",
        "xp_per_solve": 26,
    },
    {
        "id": "chem-ammonia",
        "name": "Making Ammonia",
        "emoji": "\U0001F9EA",
        "tagline": "Balance nitrogen and hydrogen with your movements.",
        "subject": "chemistry",
        "mechanic": "balance-equation",
        "chem_id": "ammonia",
        "color": "#A855F7",
        "xp_per_solve": 28,
    },
    {
        "id": "chem-rust",
        "name": "Rusting Iron",
        "emoji": "\U0001FA9B",
        "tagline": "Balance iron and oxygen to model rust forming.",
        "subject": "chemistry",
        "mechanic": "balance-equation",
        "chem_id": "rust",
        "color": "#F59E0B",
        "xp_per_solve": 26,
    },
    {
        "id": "chem-combustion",
        "name": "Burning Methane",
        "emoji": "\U0001F525",
        "tagline": "The trickiest one — three elements to balance at once.",
        "subject": "chemistry",
        "mechanic": "balance-equation",
        "chem_id": "combustion",
        "color": "#FB7185",
        "xp_per_solve": 32,
    },
    {
        "id": "chem-salt",
        "name": "Making Table Salt",
        "emoji": "\U0001F9C2",
        "tagline": "Balance sodium and chlorine to make NaCl.",
        "subject": "chemistry",
        "mechanic": "balance-equation",
        "chem_id": "salt",
        "color": "#10B981",
        "xp_per_solve": 24,
    },
    {
        "id": "chem-magnesium",
        "name": "Burning Magnesium",
        "emoji": "\u2728",
        "tagline": "Balance magnesium and oxygen.",
        "subject": "chemistry",
        "mechanic": "balance-equation",
        "chem_id": "magnesium_oxide",
        "color": "#EC4899",
        "xp_per_solve": 24,
    },
    {
        "id": "agri-crop-id",
        "name": "Crop Detective",
        "emoji": "\U0001F955",
        "tagline": "Move to spot which crop is which.",
        "subject": "agriculture",
        "mechanic": "move-select",
        "topic": "crop-id",
        "color": "#84CC16",
        "xp_per_solve": 16,
    },
    {
        "id": "agri-crop-disease",
        "name": "Crop Doctor",
        "emoji": "\U0001FA79",
        "tagline": "Spot the signs of common crop diseases.",
        "subject": "agriculture",
        "mechanic": "move-select",
        "topic": "crop-disease",
        "color": "#F59E0B",
        "xp_per_solve": 18,
    },
    {
        "id": "agri-soil",
        "name": "Soil Scientist",
        "emoji": "\U0001F331",
        "tagline": "Learn what N-P-K nutrients do for plants.",
        "subject": "agriculture",
        "mechanic": "move-select",
        "topic": "soil-nutrients",
        "color": "#10B981",
        "xp_per_solve": 18,
    },
    {
        "id": "agri-pests",
        "name": "Bug Patrol",
        "emoji": "\U0001F41E",
        "tagline": "Tell friendly bugs from crop-destroying pests.",
        "subject": "agriculture",
        "mechanic": "move-select",
        "topic": "pests",
        "color": "#EC4899",
        "xp_per_solve": 16,
    },
    {
        "id": "agri-seasons",
        "name": "Planting Seasons",
        "emoji": "\U0001F4C6",
        "tagline": "Match crops to the season they grow best in.",
        "subject": "agriculture",
        "mechanic": "move-select",
        "topic": "seasons",
        "color": "#38BDF8",
        "xp_per_solve": 16,
    },
    {
        "id": "agri-irrigation",
        "name": "Water Wise",
        "emoji": "\U0001F4A6",
        "tagline": "Discover the smartest ways to water crops.",
        "subject": "agriculture",
        "mechanic": "move-select",
        "topic": "irrigation",
        "color": "#22D3EE",
        "xp_per_solve": 18,
    },
    {
        "id": "sci-space",
        "name": "Space Explorer",
        "emoji": "\U0001F680",
        "tagline": "Blast off with questions about planets and space.",
        "subject": "science",
        "mechanic": "move-select",
        "topic": "space",
        "color": "#A855F7",
        "xp_per_solve": 18,
    },
    {
        "id": "sci-body",
        "name": "Body Basics",
        "emoji": "\U0001FAC0",
        "tagline": "Learn how the amazing human body works.",
        "subject": "science",
        "mechanic": "move-select",
        "topic": "body",
        "color": "#FB7185",
        "xp_per_solve": 18,
    },
    {
        "id": "sci-animals",
        "name": "Animal Kingdom",
        "emoji": "\U0001F98B",
        "tagline": "Test your knowledge of amazing animals.",
        "subject": "science",
        "mechanic": "move-select",
        "topic": "animals",
        "color": "#F59E0B",
        "xp_per_solve": 18,
    },
    {
        "id": "sci-energy",
        "name": "Energy & Matter",
        "emoji": "\u26A1",
        "tagline": "Explore energy, states of matter, and photosynthesis.",
        "subject": "science",
        "mechanic": "move-select",
        "topic": "energy",
        "color": "#10B981",
        "xp_per_solve": 20,
    },
    {
        "id": "sci-weather",
        "name": "Weather Watch",
        "emoji": "\U0001F326\uFE0F",
        "tagline": "Learn what causes thunder, clouds, and the seasons.",
        "subject": "science",
        "mechanic": "move-select",
        "topic": "weather",
        "color": "#38BDF8",
        "xp_per_solve": 18,
    },
]


def get_stem_puzzle(puzzle_id: str) -> Dict[str, Any] | None:
    return next((p for p in STEM_PUZZLES if p["id"] == puzzle_id), None)
