"""Dashboard statistics computed from the user's stored analyses."""

from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Analysis, User
from app.schemas import AnalysisOut, DashboardStats, MOODS
from app.security import get_current_user

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
def stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Analysis.predicted_mood, func.count(Analysis.id))
        .filter(Analysis.user_id == current_user.id)
        .group_by(Analysis.predicted_mood)
        .all()
    )
    counts = {mood: 0 for mood in MOODS}
    for mood, count in rows:
        counts[mood] = count

    total = sum(counts.values())
    most_frequent = max(counts, key=counts.get) if total else None

    recent_rows = (
        db.query(Analysis)
        .filter(Analysis.user_id == current_user.id)
        .order_by(Analysis.created_at.desc())
        .limit(10)
        .all()
    )
    recent = [AnalysisOut.model_validate(r).model_dump(mode="json") for r in recent_rows]

    averages = (
        db.query(func.avg(Analysis.confidence), func.count(Analysis.id))
        .filter(Analysis.user_id == current_user.id)
        .first()
    )
    average_confidence = round(float(averages[0]), 4) if averages and averages[0] is not None else None

    today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today_count = (
        db.query(func.count(Analysis.id))
        .filter(Analysis.user_id == current_user.id, Analysis.created_at >= today_start)
        .scalar()
        or 0
    )

    feedback_total = (
        db.query(func.count(Analysis.id))
        .filter(Analysis.user_id == current_user.id, Analysis.feedback.isnot(None))
        .scalar()
        or 0
    )
    feedback_correct = (
        db.query(func.count(Analysis.id))
        .filter(Analysis.user_id == current_user.id, Analysis.feedback == 1)
        .scalar()
        or 0
    )

    since = datetime.now(timezone.utc) - timedelta(days=29)
    grouped = (
        db.query(
            func.date(Analysis.created_at).label("day"),
            func.count(Analysis.id).label("count"),
        )
        .filter(Analysis.user_id == current_user.id, Analysis.created_at >= since)
        .group_by("day")
        .all()
    )
    per_day = {str(day): count for day, count in grouped}

    activity = []
    today = datetime.now(timezone.utc).date()
    for offset in range(29, -1, -1):
        day = (today - timedelta(days=offset)).isoformat()
        activity.append({"date": day, "count": per_day.get(day, 0)})

    return {
        "total_analyses": total,
        "counts": counts,
        "most_frequent_mood": most_frequent,
        "recent": recent,
        "activity": activity,
        "average_confidence": average_confidence,
        "today_count": today_count,
        "feedback_total": feedback_total,
        "feedback_correct": feedback_correct,
    }
