"""Analysis request/response schemas."""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AnalyzeRequest(BaseModel):
    text: str = Field(min_length=1, max_length=1000)

    @field_validator("text")
    @classmethod
    def non_blank(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("Type a sentence first.")
        return v


class AnalyzeResponse(BaseModel):
    id: int
    original_text: str
    primary_emotion: str
    confidence: float
    secondary_emotion: Optional[str] = None
    emotion_probabilities: dict[str, float]
    intensity: str
    keywords: list[str]
    explanation: str
    suggestions: list[str]
    uncertainty_warning: bool
    model_name: str
    saved: bool = False
    feedback: Optional[int] = None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class AnalysisOut(AnalyzeResponse):
    pass
