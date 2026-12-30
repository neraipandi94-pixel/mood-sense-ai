"""Orchestrates model inference + structured result persistence."""

import json
import re

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.ai.emotion_model import ModelNotReady, get_engine
from app.ai.features import (
    build_explanation,
    calculate_intensity,
    extract_keywords,
    needs_uncertainty_warning,
    suggestions_for,
)
from app.config import get_settings
from app.models import MoodAnalysis, User


def _is_unsupported_language(text: str) -> bool:
    """Conservative heuristic: flag scripts outside Latin/Greek/Cyrillic/CJK/emoji."""
    letters = [c for c in text if c.isalpha()]
    if len(letters) < 4:
        return False
    known = sum(1 for c in letters if ("\u0041" <= c <= "\u024f") or ("\u0400" <= c <= "\u052f") or ("\u4e00" <= c <= "\u9fff") or ("\u3040" <= c <= "\u30ff"))
    return known / len(letters) < 0.6


def validate_text(raw: str) -> str:
    text = raw.strip()
    limit = get_settings().max_text_length
    if not text:
        raise HTTPException(status_code=400, detail="Type a sentence first.")
    if len(text) > limit:
        raise HTTPException(status_code=400, detail=f"Keep it under {limit} characters.")
    if _is_unsupported_language(text):
        raise HTTPException(
            status_code=400,
            detail="This model is trained for English text. Please enter an English sentence.",
        )
    return text


def analyze_and_store(text: str, user: User, db: Session) -> MoodAnalysis:
    clean = validate_text(text)
    engine = get_engine()
    try:
        prediction = engine.predict(clean)
    except ModelNotReady as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    probabilities = prediction["probabilities"]
    primary = prediction["primary"]
    secondary = prediction["secondary"]
    confidence = float(probabilities.get(primary, 0.0))
    keywords = extract_keywords(clean)
    intensity = calculate_intensity(clean, confidence)
    explanation = build_explanation(clean, primary, secondary, probabilities, keywords, confidence)
    suggestions = suggestions_for(primary)
    uncertainty = needs_uncertainty_warning(clean, confidence, probabilities)

    record = MoodAnalysis(
        user_id=user.id,
        input_text=clean,
        primary_emotion=primary,
        secondary_emotion=secondary,
        confidence=confidence,
        intensity=intensity,
        emotion_probabilities=json.dumps(probabilities),
        explanation=explanation,
        keywords=json.dumps(keywords, ensure_ascii=False),
        suggestions=json.dumps(suggestions, ensure_ascii=False),
        uncertainty_warning=uncertainty,
        model_name=prediction["model_name"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def serialize(record: MoodAnalysis) -> dict:
    return {
        "id": record.id,
        "original_text": record.input_text,
        "primary_emotion": record.primary_emotion,
        "secondary_emotion": record.secondary_emotion,
        "confidence": record.confidence,
        "emotion_probabilities": json.loads(record.emotion_probabilities or "{}"),
        "intensity": record.intensity,
        "keywords": json.loads(record.keywords or "[]"),
        "explanation": record.explanation,
        "suggestions": json.loads(record.suggestions or "[]"),
        "uncertainty_warning": bool(record.uncertainty_warning),
        "model_name": record.model_name,
        "saved": bool(record.saved),
        "feedback": record.feedback,
        "created_at": record.created_at,
    }
