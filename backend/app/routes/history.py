"""History endpoints with search, filter, sort, pagination, saved insights and deletion."""

import csv
import io
import math

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MoodAnalysis, User
from app.schemas.history import FeedbackRequest, HistoryPage, SaveToggleRequest
from app.security.deps import get_current_user
from app.services.analysis_service import serialize

router = APIRouter(prefix="/api", tags=["history"])


def _query(db: Session, user: User):
    return db.query(MoodAnalysis).filter(MoodAnalysis.user_id == user.id)


@router.get("/history", response_model=HistoryPage)
def list_history(
    search: str = "",
    emotion: str = "",
    sort: str = "newest",
    saved: bool | None = None,
    page: int = 1,
    page_size: int = 10,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    page = max(1, page)
    page_size = max(1, min(page_size, 100))
    q = _query(db, current_user)
    if search.strip():
        q = q.filter(MoodAnalysis.input_text.ilike(f"%{search.strip()}%"))
    if emotion.strip():
        q = q.filter(MoodAnalysis.primary_emotion.ilike(emotion.strip()))
    if saved is not None:
        q = q.filter(MoodAnalysis.saved == saved)
    q = q.order_by(
        MoodAnalysis.created_at.desc() if sort == "newest" else MoodAnalysis.created_at.asc()
    )
    total = q.count()
    items = q.offset((page - 1) * page_size).limit(page_size).all()
    return HistoryPage(
        items=[serialize(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
        pages=max(1, math.ceil(total / page_size)),
    )


@router.get("/history/{analysis_id}")
def get_history_record(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = _query(db, current_user).filter(MoodAnalysis.id == analysis_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return serialize(record)


@router.patch("/history/{analysis_id}/save")
def toggle_saved(
    analysis_id: int,
    payload: SaveToggleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = _query(db, current_user).filter(MoodAnalysis.id == analysis_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    record.saved = payload.saved
    db.commit()
    return serialize(record)


@router.post("/history/{analysis_id}/feedback")
def record_feedback(
    analysis_id: int,
    payload: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = _query(db, current_user).filter(MoodAnalysis.id == analysis_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    record.feedback = 1 if payload.correct else 0
    db.commit()
    return serialize(record)


@router.delete("/history/{analysis_id}")
def delete_history_record(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = _query(db, current_user).filter(MoodAnalysis.id == analysis_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    db.delete(record)
    db.commit()
    return {"message": "Analysis record deleted.", "deleted_id": analysis_id}


@router.delete("/history")
def clear_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    deleted = _query(db, current_user).delete(synchronize_session=False)
    db.commit()
    return {"message": "History cleared.", "deleted_count": deleted}


@router.get("/export/csv")
def export_csv(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([
        "id", "input_text", "primary_emotion", "secondary_emotion", "confidence",
        "intensity", "keywords", "saved", "created_at",
    ])
    for r in _query(db, current_user).order_by(MoodAnalysis.created_at.desc()):
        writer.writerow([
            r.id, r.input_text, r.primary_emotion, r.secondary_emotion or "",
            r.confidence, r.intensity, "|".join(serialize(r)["keywords"]),
            r.saved, r.created_at.isoformat(),
        ])
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=moodsense_history.csv"},
    )
