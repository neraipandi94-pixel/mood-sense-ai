"""Loads the trained joblib model and returns real predictions."""

import threading
from pathlib import Path

import joblib

MODEL_PATH = Path(__file__).resolve().parents[2] / "ml" / "mood_model.joblib"

_lock = threading.Lock()
_bundle: dict | None = None
_load_error: str | None = None


class ModelNotReady(RuntimeError):
    """Raised when the trained model file is missing or unusable."""


def _load() -> None:
    global _bundle, _load_error
    with _lock:
        if _bundle is None and _load_error is None:
            try:
                _bundle = joblib.load(MODEL_PATH)
            except Exception as exc:  # missing or corrupt file
                _load_error = str(exc)


def predict_mood(text: str) -> dict:
    """Return {'mood', 'confidence', 'scores'} from the trained model.

    Confidence is the model's highest class probability for this sentence.
    It expresses how strongly the model prefers that mood, not a guarantee
    that the prediction is correct.
    """
    _load()
    if _bundle is None:
        raise ModelNotReady(
            "Mood model unavailable. Train it with 'python ml/train.py' and restart the server."
        )
    try:
        features = _bundle["vectorizer"].transform([text])
        probabilities = _bundle["classifier"].predict_proba(features)[0]
        classes = _bundle["classes"]
    except Exception as exc:
        raise ModelNotReady(f"Model failed while predicting: {exc}") from exc

    ranked = sorted(zip(classes, probabilities), key=lambda pair: -pair[1])
    return {
        "mood": str(ranked[0][0]),
        "confidence": round(float(ranked[0][1]), 4),
        "scores": {str(mood): round(float(score), 4) for mood, score in ranked},
    }
