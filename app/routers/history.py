"""History endpoints and CSV export, always scoped to the logged-in user."""

import csv
import io

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Analysis, User
from app.schemas import AnalysisOut, DashboardStats, FeedbackRequest, MOODS
from app.security import get_current_user

router = APIRouter(prefix="/api", tags=["history"])


def _user_query(db: Session, user: User):
    return db.query(Analysis).filter(Analysis.user_id == user.id)


@router.get("/history")
def list_history(
    search: str = "",
    mood: str = "",
    sort: str = "newest",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = _user_query(db, current_user)
    if search:
        query = query.filter(Analysis.input_text.ilike(f"%{search}%"))
    if mood:
        mood = mood.strip().title()
        if mood not in MOODS:
            raise HTTPException(status_code=400, detail=f"Unknown mood filter: {mood}")
        query = query.filter(Analysis.predicted_mood == mood)
    query = query.order_by(
        Analysis.created_at.desc() if sort == "newest" else Analysis.created_at.asc()
    )
    records = query.limit(500).all()
    return [AnalysisOut.model_validate(r).model_dump(mode="json") for r in records]


@router.get("/history/{analysis_id}")
def get_history_record(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = _user_query(db, current_user).filter(Analysis.id == analysis_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    return AnalysisOut.model_validate(record).model_dump(mode="json")


@router.delete("/history/{analysis_id}")
def delete_history_record(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = _user_query(db, current_user).filter(Analysis.id == analysis_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    db.delete(record)
    db.commit()
    return {"message": "Record deleted.", "deleted_id": analysis_id}


@router.post("/history/{analysis_id}/feedback")
def record_feedback(
    analysis_id: int,
    payload: FeedbackRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = _user_query(db, current_user).filter(Analysis.id == analysis_id).first()
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis record not found.")
    record.feedback = 1 if payload.correct else 0
    db.commit()
    db.refresh(record)
    return AnalysisOut.model_validate(record).model_dump(mode="json")


@router.delete("/history")
def clear_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    deleted = _user_query(db, current_user).delete(synchronize_session=False)
    db.commit()
    return {"message": "History cleared.", "deleted_count": deleted}


@router.get("/export/csv")
def export_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["id", "input_text", "predicted_mood", "confidence", "created_at"])
    for record in _user_query(db, current_user).order_by(Analysis.created_at.desc()):
        writer.writerow(
            [record.id, record.input_text, record.predicted_mood, record.confidence, record.created_at.isoformat()]
        )
    buffer.seek(0)
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=moodsense_history.csv"},
    )
