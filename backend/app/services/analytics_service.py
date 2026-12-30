"""Real database aggregations for analytics — no synthetic or mock data."""

from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.ai.emotion_model import HF_LABEL_MAP, LOCAL_EMOTIONS
from app.models import MoodAnalysis, User


def _parse_range(start: date | None, end: date | None, default_days: int) -> tuple[datetime, datetime]:
    today = datetime.now(timezone.utc).date()
    end_d = end or today
    start_d = start or (end_d - timedelta(days=default_days - 1))
    if start_d > end_d:
        start_d, end_d = end_d, start_d
    start_dt = datetime.combine(start_d, datetime.min.time(), tzinfo=timezone.utc)
    end_dt = datetime.combine(end_d, datetime.max.time(), tzinfo=timezone.utc)
    return start_dt, end_dt


def _rows(db: Session, user: User, start_dt: datetime, end_dt: datetime) -> list[MoodAnalysis]:
    return (
        db.query(MoodAnalysis)
        .filter(
            MoodAnalysis.user_id == user.id,
            MoodAnalysis.created_at >= start_dt,
            MoodAnalysis.created_at <= end_dt,
        )
        .order_by(MoodAnalysis.created_at.asc())
        .all()
    )


def overview(db: Session, user: User) -> dict:
    rows = _rows(db, user, datetime.min.replace(tzinfo=timezone.utc), datetime.max.replace(tzinfo=timezone.utc))
    total = len(rows)
    counts: dict[str, int] = defaultdict(int)
    for r in rows:
        counts[r.primary_emotion] += 1
    most = max(counts, key=counts.get) if counts else None
    avg = round(sum(r.confidence for r in rows) / total, 4) if total else None

    confidence_buckets = {"0-40%": 0, "40-60%": 0, "60-80%": 0, "80-100%": 0}
    for r in rows:
        c = r.confidence * 100
        key = "0-40%" if c < 40 else "40-60%" if c < 60 else "60-80%" if c < 80 else "80-100%"
        confidence_buckets[key] += 1

    positive = {"Happy", "Joy", "Love", "Excitement"}
    negative = {"Sadness", "Anger", "Fear", "Anxiety", "Disgust"}
    categories = {"Positive": 0, "Negative": 0, "Neutral": 0, "Other": 0}
    for r in rows:
        e = r.primary_emotion
        if e in positive:
            categories["Positive"] += 1
        elif e in negative:
            categories["Negative"] += 1
        elif e == "Neutral":
            categories["Neutral"] += 1
        else:
            categories["Other"] += 1

    week_start = datetime.now(timezone.utc).date() - timedelta(days=6)
    weekly: dict[str, int] = defaultdict(int)
    for r in rows:
        if r.created_at.date() >= week_start:
            weekly[r.primary_emotion] += 1

    today = datetime.now(timezone.utc).date()
    recent = sorted(rows, key=lambda r: r.created_at, reverse=True)[:6]
    from app.services.analysis_service import serialize

    return {
        "total_analyses": total,
        "most_detected_emotion": most,
        "average_confidence": avg,
        "confidence_distribution": confidence_buckets,
        "emotion_category_distribution": categories,
        "weekly_emotion_distribution": dict(weekly),
        "analyses_today": sum(1 for r in rows if r.created_at.date() == today),
        "saved_count": sum(1 for r in rows if r.saved),
        "recent_analyses": [serialize(r) for r in recent],
        "available_labels": list(HF_LABEL_MAP.values()),
    }


def _bucketed(
    db: Session,
    user: User,
    granularity: str,
    start: date | None,
    end: date | None,
    default_days: int,
) -> dict:
    start_dt, end_dt = _parse_range(start, end, default_days)
    rows = _rows(db, user, start_dt, end_dt)
    groups: dict[str, list[MoodAnalysis]] = defaultdict(list)

    for r in rows:
        d = r.created_at.date()
        if granularity == "daily":
            key = d.isoformat()
        elif granularity == "weekly":
            monday = d - timedelta(days=d.weekday())
            key = monday.isoformat()
        else:
            key = d.strftime("%Y-%m")
        groups[key].append(r)

    if granularity == "daily":
        cursor = start_dt.date()
        while cursor <= end_dt.date():
            groups.setdefault(cursor.isoformat(), [])
            cursor += timedelta(days=1)
    elif granularity == "weekly":
        cursor = start_dt.date() - timedelta(days=start_dt.date().weekday())
        end_d = end_dt.date()
        while cursor <= end_d:
            groups.setdefault(cursor.isoformat(), [])
            cursor += timedelta(days=7)
    else:
        cursor = start_dt.date().replace(day=1)
        end_d = end_dt.date().replace(day=1)
        while cursor <= end_d:
            groups.setdefault(cursor.strftime("%Y-%m"), [])
            cursor = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)

    points = []
    for key in sorted(groups):
        bucket = groups[key]
        emotions: dict[str, int] = defaultdict(int)
        for r in bucket:
            emotions[r.primary_emotion] += 1
        points.append({
            "label": key,
            "count": len(bucket),
            "average_confidence": round(sum(r.confidence for r in bucket) / len(bucket), 4) if bucket else None,
            "emotions": dict(emotions),
        })
    return {"points": points, "total": len(rows)}


def daily(db: Session, user: User, start: date | None, end: date | None) -> dict:
    return _bucketed(db, user, "daily", start, end, 14)


def weekly(db: Session, user: User, start: date | None, end: date | None) -> dict:
    return _bucketed(db, user, "weekly", start, end, 84)


def monthly(db: Session, user: User, start: date | None, end: date | None) -> dict:
    return _bucketed(db, user, "monthly", start, end, 365)


def distribution(db: Session, user: User, start: date | None, end: date | None) -> dict:
    start_dt, end_dt = _parse_range(start, end, 365)
    rows = _rows(db, user, start_dt, end_dt)
    counts: dict[str, int] = defaultdict(int)
    for r in rows:
        counts[r.primary_emotion] += 1
    return {
        "labels": sorted(counts),
        "counts": dict(sorted(counts.items())),
        "total": len(rows),
        "supported_labels": list(HF_LABEL_MAP.values()) if get_backend() == "huggingface" else LOCAL_EMOTIONS,
    }


def get_backend() -> str:
    from app.ai.emotion_model import get_engine
    return get_engine().backend
