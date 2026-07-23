"""
Rule-based phase content: health tips, predicted mood, and preview
food/exercise suggestions, all keyed purely off the current cycle phase
(as detected by predictions.CyclePrediction). No machine learning —
every entry below is a fixed, explainable lookup table.
"""

from .predictions import PHASE_MENSTRUAL, PHASE_FOLLICULAR, PHASE_OVULATION, PHASE_LUTEAL

# ── Health tips + expected symptoms per phase ──────────────────────────────
PHASE_HEALTH_INFO = {
    PHASE_MENSTRUAL: {
        'summary': 'Energy is typically lowest today. Mild cramps are common.',
        'expected_symptoms': ['Tired', 'Mild cramps', 'Rest recommended'],
        'tip': 'Prioritize rest and gentle movement. A heating pad and warm fluids can ease cramps.',
    },
    PHASE_FOLLICULAR: {
        'summary': 'Rising estrogen typically brings increasing energy and focus.',
        'expected_symptoms': ['Energy increasing', 'Better concentration'],
        'tip': 'This is usually a great window for tackling harder tasks or starting a new workout routine.',
    },
    PHASE_OVULATION: {
        'summary': 'Energy and confidence are typically at their peak; fertility is highest.',
        'expected_symptoms': ['High energy', 'Fertility highest', 'Increased confidence'],
        'tip': 'Great day for socializing or higher-intensity activity — just stay hydrated.',
    },
    PHASE_LUTEAL: {
        'summary': 'Progesterone rises then drops, which can bring PMS symptoms.',
        'expected_symptoms': ['Mood swings possible', 'PMS symptoms', 'Cravings', 'Fatigue'],
        'tip': 'Keep an eye on cravings and irritability. Lighter exercise and consistent sleep help ease PMS.',
    },
}

# ── Predicted mood per phase ────────────────────────────────────────────────
# 'matches' lists the MoodEntry.MOOD_CHOICES keys that count as "on target"
# when comparing this prediction against what the user actually logs.
PREDICTED_MOOD = {
    PHASE_MENSTRUAL: {'label': 'Tired', 'matches': ['tired', 'calm']},
    PHASE_FOLLICULAR: {'label': 'Happy', 'matches': ['happy', 'energetic', 'calm']},
    PHASE_OVULATION: {'label': 'Energetic', 'matches': ['energetic', 'happy']},
    PHASE_LUTEAL: {'label': 'Moody', 'matches': ['irritable', 'anxious', 'sad', 'angry']},
}

# ── Food suggestion per phase (used by dashboard preview + Module 9 page) ──
PHASE_FOOD_PREVIEW = {
    PHASE_MENSTRUAL: {
        'foods': ['Spinach', 'Eggs', 'Dates'],
        'limit': ['Salty snacks', 'Excess caffeine', 'Alcohol'],
        'why': 'Iron-rich foods help replace what is lost during your period, and B-vitamins help combat fatigue.',
    },
    PHASE_FOLLICULAR: {
        'foods': ['Chicken', 'Vegetables', 'Fruit'],
        'limit': ['Heavy fried foods'],
        'why': 'Lean protein and fresh produce support the rising energy of this phase and help fuel more active days.',
    },
    PHASE_OVULATION: {
        'foods': ['Fish', 'Nuts', 'Berries'],
        'limit': ['Excess sugar'],
        'why': 'Omega-3s and antioxidants support peak energy, hormone balance, and egg quality around ovulation.',
    },
    PHASE_LUTEAL: {
        'foods': ['Dark chocolate', 'Bananas', 'Oats', 'Almonds'],
        'limit': ['High-sodium foods', 'Excess caffeine', 'Refined sugar'],
        'why': 'Magnesium-rich foods and complex carbs can help ease PMS symptoms, cravings, and mood swings.',
    },
}

# ── Exercise suggestion per phase (used by dashboard preview + Module 10 page) ──
PHASE_EXERCISE_PREVIEW = {
    PHASE_MENSTRUAL: {
        'exercises': ['Walking', 'Stretching'],
        'intensity': 'Low',
        'duration': '15–25 minutes',
        'why': 'Low-impact movement supports circulation and can ease cramps without adding strain while energy is low.',
    },
    PHASE_FOLLICULAR: {
        'exercises': ['Running', 'Gym'],
        'intensity': 'Moderate–High',
        'duration': '30–45 minutes',
        'why': 'Rising estrogen typically brings more energy and faster recovery, making this a good window for harder training.',
    },
    PHASE_OVULATION: {
        'exercises': ['Strength training', 'Cycling'],
        'intensity': 'High',
        'duration': '30–45 minutes',
        'why': 'Energy and strength typically peak around ovulation, making this the best time for your most intense workouts.',
    },
    PHASE_LUTEAL: {
        'exercises': ['Yoga', 'Pilates'],
        'intensity': 'Low–Moderate',
        'duration': '20–35 minutes',
        'why': 'Gentler, grounding exercise can help offset PMS-related fatigue, bloating, and mood swings.',
    },
}


def get_health_tip(phase):
    return PHASE_HEALTH_INFO.get(phase)


def get_predicted_mood(phase):
    return PREDICTED_MOOD.get(phase)


def get_food_preview(phase):
    return PHASE_FOOD_PREVIEW.get(phase)


def get_exercise_preview(phase):
    return PHASE_EXERCISE_PREVIEW.get(phase)


def compare_predicted_vs_actual(phase, actual_mood_entry):
    """
    Compares today's phase-predicted mood against a logged MoodEntry
    (if the user logged one today). Returns a dict describing the
    comparison, or None if there's nothing to compare.
    """
    predicted = get_predicted_mood(phase)
    if not predicted or not actual_mood_entry:
        return None

    matched = actual_mood_entry.mood in predicted['matches']
    return {
        'predicted_label': predicted['label'],
        'actual_label': actual_mood_entry.get_mood_display(),
        'matched': matched,
    }
