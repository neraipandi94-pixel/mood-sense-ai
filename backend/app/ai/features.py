"""Documented post-processing: keywords, intensity, explanation, suggestions.

These helpers *describe* the model's probability output and surface salient
vocabulary; they do not claim to be causal explanations of the transformer's
internal activations.
"""

import re
from pathlib import Path

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "so", "to", "of", "in", "on", "at",
    "for", "with", "by", "from", "is", "am", "are", "was", "were", "be", "been",
    "it", "i", "me", "my", "we", "our", "you", "your", "he", "she", "they", "them",
    "this", "that", "these", "those", "very", "really", "just", "today", "now",
    "have", "has", "had", "do", "did", "does", "will", "would", "can", "could",
    "about", "into", "out", "up", "down", "after", "before", "when", "while",
}

INTENSIFIERS = {
    "extremely", "incredibly", "absolutely", "totally", "completely", "so",
    "very", "really", "super", "totally", "utterly", "deeply", "hugely",
    "terribly", "awfully", "highly", "massively", "unbelievably",
}

NEGATIONS = {"not", "never", "no", "nothing", "nobody", "cannot", "cant", "don't", "didn't", "isn't", "wasn't"}

EMOJI_LEXICON = {
    "😊": "Happy", "😄": "Happy", "😂": "Happy", "🥰": "Love", "❤️": "Love",
    "😢": "Sadness", "😭": "Sadness", "😠": "Anger", "😡": "Anger",
    "😨": "Fear", "😱": "Surprise", "😮": "Surprise", "😴": "Boredom",
}

EMOTION_DESCRIPTIONS = {
    "Happy": "positive, upbeat language",
    "Joy": "positive, upbeat language",
    "Sadness": "language associated with loss, disappointment or low mood",
    "Anger": "frustration, irritation or hostile phrasing",
    "Fear": "worry, threat or apprehension",
    "Surprise": "astonishment or unexpected events",
    "Disgust": "aversion or strong disapproval",
    "Love": "affection, warmth or attachment",
    "Excitement": "anticipation, energy or enthusiasm",
    "Anxiety": "nervousness or unease about what may happen",
    "Boredom": "tedium, monotony or lack of engagement",
    "Neutral": "factual or emotionally balanced phrasing",
}

SUGGESTIONS: dict[str, list[str]] = {
    "Happy": [
        "Note what made this moment positive so you can revisit it later.",
        "Share the good news with someone you appreciate.",
        "Take a short pause to savour the moment before moving on.",
    ],
    "Sadness": [
        "Be gentle with yourself; difficult feelings are valid.",
        "Consider reaching out to someone you trust for a conversation.",
        "A short walk, water, or a quiet break can help you reset.",
    ],
    "Anger": [
        "Pause before responding; a few slow breaths can lower the intensity.",
        "Try naming the specific boundary or need behind the frustration.",
        "Step away briefly if the situation feels heated.",
    ],
    "Fear": [
        "Break the worry into one small, concrete next step.",
        "Check which parts are within your control right now.",
        "Ground yourself with five things you can see around you.",
    ],
    "Anxiety": [
        "Try a slow exhale longer than your inhale for a minute.",
        "Write down the worry and one practical action you can take.",
        "Limit repeated re-reading of the same unsettling thought.",
    ],
    "Surprise": [
        "Give yourself a moment to process before reacting.",
        "Note what was unexpected and whether it changes your plans.",
    ],
    "Disgust": [
        "Notice what value or boundary feels violated here.",
        "It is okay to step back from something that feels unpleasant.",
    ],
    "Love": [
        "Consider telling the person or people involved what they mean to you.",
        "Record a small detail you want to remember about this feeling.",
    ],
    "Excitement": [
        "Channel the energy into one clear first step.",
        "Capture the expectation so you can reflect on it afterwards.",
    ],
    "Boredom": [
        "Choose one small, low-effort activity to change the pace.",
        "Switch environments for five minutes to refresh attention.",
    ],
    "Neutral": [
        "No strong emotional signal detected; check in with yourself if you expected one.",
        "Use this steady state to tackle a simple task or plan ahead.",
    ],
}


def extract_keywords(text: str, limit: int = 6) -> list[str]:
    """Return salient tokens (including emoji cues) without claiming causality."""
    words = re.findall(r"[A-Za-z][A-Za-z'’-]{2,}", text.lower())
    cues: list[str] = []
    for token in words:
        clean = token.strip("'’-")
        if clean in STOPWORDS or clean in INTENSIFIERS or clean in NEGATIONS:
            continue
        if clean not in cues:
            cues.append(clean)
    for emoji, _ in EMOJI_LEXICON.items():
        if emoji in text and emoji not in cues:
            cues.append(emoji)
    return cues[:limit]


def calculate_intensity(text: str, confidence: float) -> str:
    """Documented heuristic intensity score from confidence + lexical cues.

    score = confidence
          + 0.12 per intensifier (capped at 0.24)
          + 0.08 for exclamation marks (capped at 0.16)
          + 0.08 for ALL-CAPS words (capped at 0.08)
          + 0.06 for emoji emotional cues (capped at 0.12)

    Low < 0.52, Medium 0.52–0.74, High >= 0.75.
    """
    lower = text.lower()
    tokens = re.findall(r"[a-z']+", lower)
    intensifier_bonus = min(0.24, sum(0.12 for t in tokens if t in INTENSIFIERS))
    exclamation_bonus = min(0.16, text.count("!") * 0.08)
    caps_words = re.findall(r"\b[A-Z]{3,}\b", text)
    caps_bonus = 0.08 if caps_words else 0.0
    emoji_bonus = min(0.12, sum(0.06 for e in EMOJI_LEXICON if e in text))
    score = confidence + intensifier_bonus + exclamation_bonus + caps_bonus + emoji_bonus
    if score >= 0.75:
        return "High"
    if score >= 0.52:
        return "Medium"
    return "Low"


def build_explanation(
    text: str,
    primary: str,
    secondary: str | None,
    probabilities: dict[str, float],
    keywords: list[str],
    confidence: float,
) -> str:
    desc = EMOTION_DESCRIPTIONS.get(primary, f"'{primary.lower()}' language")
    pct = round(confidence * 100, 1)
    parts = [
        f"The model classified this text as {primary} ({pct}% probability), "
        f"based on {desc}."
    ]
    if secondary:
        parts.append(
            f"{secondary} also received notable support "
            f"({round(probabilities.get(secondary, 0) * 100, 1)}%), suggesting mixed emotional cues."
        )
    words = [k for k in keywords if not k.startswith(("😊", "😄", "😂", "🥰", "❤", "😢", "😭", "😠", "😡", "😨", "😱", "😮", "😴"))]
    if words:
        parts.append("Prominent words in the sentence include " + ", ".join(f"“{w}”" for w in words[:4]) + ".")
    else:
        parts.append("The sentence is short or contains limited descriptive vocabulary.")
    if len(text.split()) <= 4:
        parts.append("Short texts carry less context, so treat this estimate with extra care.")
    if any(w in NEGATIONS for w in re.findall(r"[a-z']+", text.lower())):
        parts.append("Negation is present and can make emotion classification less reliable.")
    return " ".join(parts)


def suggestions_for(primary: str) -> list[str]:
    return SUGGESTIONS.get(primary, SUGGESTIONS["Neutral"])[:3]


def needs_uncertainty_warning(text: str, confidence: float, probabilities: dict[str, float]) -> bool:
    ranked = sorted(probabilities.values(), reverse=True)
    margin = ranked[0] - (ranked[1] if len(ranked) > 1 else 0)
    return confidence < 0.55 or margin < 0.12 or len(text.split()) <= 3
