"""History pagination schemas."""

from pydantic import BaseModel

from app.schemas.analysis import AnalysisOut


class HistoryPage(BaseModel):
    items: list[AnalysisOut]
    total: int
    page: int
    page_size: int
    pages: int


class SaveToggleRequest(BaseModel):
    saved: bool


class FeedbackRequest(BaseModel):
    correct: bool
