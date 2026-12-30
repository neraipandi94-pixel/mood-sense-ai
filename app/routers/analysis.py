"""POST /api/analyze: real model prediction saved to the user's history."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Analysis, User
from app.schemas import AnalyzeRequest, AnalyzeResponse
from app.security import get_current_user
from app.services.mood_service import ModelNotReady, predict_mood

router = APIRouter(prefix="/api", tags=["analysis"])


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze(
    payload: AnalyzeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    text = payload.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Type a sentence first.")
    if len(text) > 500:
        raise HTTPException(status_code=400, detail="Keep it under 500 characters.")

    try:
        result = predict_mood(text)
    except ModelNotReady as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    record = Analysis(
        user_id=current_user.id,
        input_text=text,
        predicted_mood=result["mood"],
        confidence=result["confidence"],
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return {
        "id": record.id,
        "mood": record.predicted_mood,
        "confidence": record.confidence,
        "created_at": record.created_at,
        "scores": result["scores"],
    }
