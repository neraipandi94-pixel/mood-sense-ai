"""Profile & settings schemas."""

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.schemas.auth import validate_password


class ProfileUpdate(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    email: Optional[EmailStr] = None
    current_password: Optional[str] = None
    new_password: Optional[str] = None

    @field_validator("new_password")
    @classmethod
    def strong(cls, v: Optional[str]) -> Optional[str]:
        return validate_password(v) if v is not None else v


class NotificationPreferences(BaseModel):
    insights: bool = True
    product: bool = False


class SettingsUpdate(BaseModel):
    theme: Optional[Literal["dark", "light"]] = None
    notification_preferences: Optional[NotificationPreferences] = None
    language: Optional[Literal["en", "es", "fr", "de"]] = None


class SettingsOut(BaseModel):
    id: int
    theme: str
    notification_preferences: dict
    language: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PasswordStrength(BaseModel):
    score: int
    label: str
    checks: dict[str, bool]
