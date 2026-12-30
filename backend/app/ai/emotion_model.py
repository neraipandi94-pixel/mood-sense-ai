"""Real NLP emotion classification engine.

Two real, locally executed backends are supported:

1. ``huggingface`` (default): ``j-hartmann/emotion-english-distilroberta-base``
   (MIT licensed) — a pretrained DistilRoBERTa transformer fine-tuned for
   emotion classification. Its *actual* label set is:
   anger, disgust, fear, joy, neutral, sadness, surprise.
   These are mapped to display names via ``HF_LABEL_MAP`` below.

2. ``local``: a scikit-learn TF-IDF + LogisticRegression classifier trained on
   the curated 10-class dataset in ``backend/ml/mood_data.csv`` and evaluated
   in ``reports/model_evaluation.txt``. This backend supports all ten requested
   categories including Love, Excitement, Anxiety and Boredom.

No prediction is ever fabricated or hardcoded: all scores come from the loaded
model's probability distribution. The model is loaded once at startup and
inference runs inside ``asyncio.to_thread`` so the event loop is never blocked.
"""

import json
import os
import threading
from pathlib import Path

from app.config import get_settings

# Set HF cache before any huggingface_hub / transformers import so downloads
# and cache lookups land on the configured drive from process start.
_settings = get_settings()
if _settings.hf_cache_dir:
    os.environ.setdefault("HF_HOME", _settings.hf_cache_dir)
os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

# Documented mapping from the transformer's native labels to UI labels.
HF_LABEL_MAP = {
    "joy": "Happy",
    "sadness": "Sadness",
    "anger": "Anger",
    "fear": "Fear",
    "surprise": "Surprise",
    "neutral": "Neutral",
    "disgust": "Disgust",
}

LOCAL_EMOTIONS = [
    "Happy", "Sadness", "Anger", "Fear", "Surprise",
    "Love", "Excitement", "Anxiety", "Boredom", "Neutral",
]


class ModelNotReady(RuntimeError):
    """Raised when the configured classifier cannot be loaded or evaluated."""


class EmotionEngine:
    """Singleton classifier loaded once per process."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._loaded = False
        self._backend: str = ""
        self._model_name: str = ""
        self._labels: list[str] = []
        self._hf_tokenizer = None
        self._hf_model = None
        self._torch = None
        self._local_bundle = None
        self._load_error: str | None = None

    @property
    def backend(self) -> str:
        return self._backend

    @property
    def model_name(self) -> str:
        return self._model_name

    @property
    def labels(self) -> list[str]:
        return list(self._labels)

    @property
    def ready(self) -> bool:
        return self._loaded

    def info(self) -> dict:
        return {
            "backend": self._backend,
            "model_name": self._model_name,
            "labels": self.labels,
            "ready": self._loaded,
            "error": self._load_error,
            "note": (
                "Probabilities reflect the model's estimate of emotional language, "
                "not certainty about a person's actual feelings."
            ),
        }

    def load(self) -> None:
        with self._lock:
            if self._loaded:
                return
            settings = get_settings()
            backend = settings.ai_backend.strip().lower()
            if backend not in ("huggingface", "local"):
                raise ModelNotReady(f"Unknown MOODSENSE_AI_BACKEND: {backend}")
            try:
                if backend == "huggingface":
                    self._load_huggingface(settings)
                else:
                    self._load_local(settings)
            except Exception as exc:  # noqa: BLE001
                self._load_error = str(exc)
                # If the transformer is unavailable, fall back to the validated
                # local model rather than failing the whole application.
                if backend == "huggingface":
                    try:
                        self._load_local(settings)
                        self._load_error = None
                    except Exception as fallback_exc:  # noqa: BLE001
                        raise ModelNotReady(
                            f"Hugging Face model unavailable ({exc}); local fallback unavailable ({fallback_exc})."
                        ) from fallback_exc
                else:
                    raise ModelNotReady(f"Could not load local emotion model: {exc}") from exc
            self._loaded = True

    def _load_huggingface(self, settings) -> None:
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer

        tokenizer = AutoTokenizer.from_pretrained(settings.hf_model_name)
        model = AutoModelForSequenceClassification.from_pretrained(settings.hf_model_name)
        model.eval()
        id2label = model.config.id2label
        labels = [HF_LABEL_MAP.get(str(id2label[i]).lower(), str(id2label[i])) for i in range(len(id2label))]
        self._hf_tokenizer = tokenizer
        self._hf_model = model
        self._torch = torch
        self._backend = "huggingface"
        self._model_name = settings.hf_model_name
        self._labels = labels

    def _load_local(self, settings) -> None:
        import joblib

        path = settings.ml_dir / "mood_model.joblib"
        if not path.exists():
            raise ModelNotReady(
                f"Local model missing at {path}. Train it with 'python backend/ml/train.py'."
            )
        bundle = joblib.load(path)
        self._local_bundle = bundle
        self._backend = "local"
        self._model_name = "local-tfidf-logistic-regression-v2"
        self._labels = list(bundle["classes"])

    def predict(self, text: str) -> dict:
        """Return {'probabilities', 'primary', 'secondary', 'model_name', 'backend'}."""
        if not self._loaded:
            self.load()
        if self._backend == "huggingface":
            scores = self._predict_hf(text)
        else:
            scores = self._predict_local(text)

        ranked = sorted(scores.items(), key=lambda kv: -kv[1])
        primary = ranked[0][0]
        # Only report a secondary emotion when it has meaningful support.
        secondary = ranked[1][0] if len(ranked) > 1 and ranked[1][1] >= 0.12 else None
        return {
            "probabilities": {k: round(float(v), 4) for k, v in ranked},
            "primary": primary,
            "secondary": secondary,
            "model_name": self._model_name,
            "backend": self._backend,
        }

    def _predict_hf(self, text: str) -> dict[str, float]:
        torch = self._torch
        try:
            with torch.inference_mode():
                encoded = self._hf_tokenizer(text, return_tensors="pt", truncation=True, max_length=256)
                logits = self._hf_model(**encoded).logits
                probs = torch.softmax(logits, dim=-1)[0].tolist()
        except Exception as exc:  # noqa: BLE001
            raise ModelNotReady(f"Transformer inference failed: {exc}") from exc
        id2label = self._hf_model.config.id2label
        return {
            HF_LABEL_MAP.get(str(id2label[i]).lower(), str(id2label[i])): float(p)
            for i, p in enumerate(probs)
        }

    def _predict_local(self, text: str) -> dict[str, float]:
        bundle = self._local_bundle
        try:
            features = bundle["vectorizer"].transform([text])
            probs = bundle["classifier"].predict_proba(features)[0]
        except Exception as exc:  # noqa: BLE001
            raise ModelNotReady(f"Local model inference failed: {exc}") from exc
        return {str(label): float(prob) for label, prob in zip(bundle["classes"], probs)}


_engine = EmotionEngine()


def get_engine() -> EmotionEngine:
    return _engine
