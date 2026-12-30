"""Persistent AI analysis record ORM model."""

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base
from app.models.user import utcnow


class MoodAnalysis(Base):
    __tablename__ = "mood_analysis"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    input_text = Column(Text, nullable=False)
    primary_emotion = Column(String(40), nullable=False, index=True)
    secondary_emotion = Column(String(40), nullable=True)
    confidence = Column(Float, nullable=False)
    intensity = Column(String(12), nullable=False, default="Medium")
    emotion_probabilities = Column(Text, nullable=False, default="{}")  # JSON
    explanation = Column(Text, nullable=False, default="")
    keywords = Column(Text, nullable=False, default="[]")  # JSON
    suggestions = Column(Text, nullable=False, default="[]")  # JSON
    feedback = Column(Integer, nullable=True)  # 1 = correct, 0 = incorrect
    saved = Column(Boolean, nullable=False, default=False, index=True)
    uncertainty_warning = Column(Boolean, nullable=False, default=False)
    model_name = Column(String(120), nullable=False, default="local")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    user = relationship("User", back_populates="analyses")
