"""SQLAlchemy ORM models for users and analyses."""

from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    theme = Column(String(10), nullable=False, default="dark")
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow)

    analyses = relationship(
        "Analysis", back_populates="user", cascade="all, delete-orphan"
    )


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True)
    user_id = Column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    input_text = Column(Text, nullable=False)
    predicted_mood = Column(String(20), nullable=False, index=True)
    confidence = Column(Float, nullable=False)
    feedback = Column(Integer, nullable=True)  # 1 = correct, 0 = incorrect, None = unrated
    created_at = Column(DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    user = relationship("User", back_populates="analyses")
