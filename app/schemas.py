"""Pydantic request/response schemas with validation."""

import re
from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

MOODS = ("Happy", "Excited", "Sad", "Angry", "Bored")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _validate_password(value: str) -> str:
    if len(value) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if not re.search(r"[A-Za-z]", value) or not re.search(r"\d", value):
        raise ValueError("Password must contain at least one letter and one digit.")
    return value


class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str
    confirm_password: str

    @field_validator("full_name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Full name cannot be blank.")
        return value

    @field_validator("password")
    @classmethod
    def strong_password(cls, value: str) -> str:
        return _validate_password(value)

    @field_validator("confirm_password")
    @classmethod
    def passwords_match(cls, value: str, info) -> str:
        password = info.data.get("password")
        if password is not None and value != password:
            raise ValueError("Passwords do not match.")
        return value


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    remember: bool = False


class UserOut(BaseModel):
    id: int
    full_name: str
    email: EmailStr
    theme: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=2000)


class AnalysisOut(BaseModel):
    id: int
    input_text: str
    predicted_mood: str
    confidence: float
    feedback: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AnalyzeResponse(BaseModel):
    id: int
    mood: str
    confidence: float
    created_at: datetime
    scores: Optional[dict] = None


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    email: Optional[EmailStr] = None
    theme: Optional[Literal["dark", "light"]] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None

    @field_validator("new_password")
    @classmethod
    def strong_password(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        return _validate_password(value)


class FeedbackRequest(BaseModel):
    correct: bool


class DashboardStats(BaseModel):
    total_analyses: int
    counts: dict
    most_frequent_mood: Optional[str]
    recent: list[AnalysisOut]
    activity: list[dict]
    average_confidence: Optional[float] = None
    today_count: int = 0
    feedback_total: int = 0
    feedback_correct: int = 0
