"""Environment-driven application configuration."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]  # moodsense-ai/


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MOODSENSE_",
        env_file=(ROOT / ".env", ROOT / "backend" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "MoodSense AI"
    app_version: str = "2.0.0"
    environment: str = "development"

    db_url: str = f"sqlite:///{ROOT / 'moodsense.db'}"
    jwt_secret: str = "moodsense-dev-secret-change-in-production-9f4c2a"
    jwt_expiry_minutes: int = 60
    remember_expiry_days: int = 7
    reset_expiry_minutes: int = 30

    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000,http://localhost:5173"

    # huggingface = j-hartmann/emotion-english-distilroberta-base (7 real labels)
    # local       = validated scikit-learn 10-class classifier trained on backend/ml/mood_data.csv
    ai_backend: str = "huggingface"
    hf_model_name: str = "j-hartmann/emotion-english-distilroberta-base"
    hf_cache_dir: str = ""
    max_text_length: int = 1000
    rate_limit_per_minute: int = 30

    # For local development/demo only: include the password-reset token in the
    # forgot-password API response so the flow can be tested without SMTP.
    expose_reset_token: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def frontend_dir(self) -> Path:
        return ROOT / "frontend"

    @property
    def ml_dir(self) -> Path:
        return ROOT / "backend" / "ml"


@lru_cache
def get_settings() -> Settings:
    return Settings()
