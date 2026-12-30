"""Analytics response schemas."""

from typing import Optional

from pydantic import BaseModel


class AnalyticsPoint(BaseModel):
    label: str
    count: int
    average_confidence: Optional[float] = None
    emotions: dict[str, int] = {}


class AnalyticsSeries(BaseModel):
    points: list[AnalyticsPoint]
    total: int


class OverviewOut(BaseModel):
    total_analyses: int
    most_detected_emotion: Optional[str] = None
    average_confidence: Optional[float] = None
    confidence_distribution: dict[str, int] = {}
    emotion_category_distribution: dict[str, int] = {}
    recent_analyses: list[dict] = []
    weekly_emotion_distribution: dict[str, int] = {}
    analyses_today: int = 0
    saved_count: int = 0
