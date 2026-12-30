"""AI analysis endpoints."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.ai.emotion_model import get_engine
from app.database import get_db
from app.models import User
from app.schemas.analysis import AnalyzeRequest, AnalyzeResponse
from app.security.deps import get_current_user
from app.services.analysis_service import analyze_and_store, serialize
from app.services.rate_limit import enforce_analysis_rate_limit

router = APIRouter(prefix="/api", tags=["analysis"])


@router.get("/model/info")
def model_info():
    return get_engine().info()


@router.post("/analyze", response_model=AnalyzeResponse, status_code=201)
def analyze(
    payload: AnalyzeRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    _limit=Depends(enforce_analysis_rate_limit),
):
    record = analyze_and_store(payload.text, current_user, db)
    return serialize(record)


@router.get("/analyze/{analysis_id}", response_model=AnalyzeResponse)
def get_analysis(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models import MoodAnalysis

    record = (
        db.query(MoodAnalysis)
        .filter(MoodAnalysis.id == analysis_id, MoodAnalysis.user_id == current_user.id)
        .first()
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return serialize(record)


@router.get("/analyze/{analysis_id}/pdf")
def download_analysis_pdf(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from fastapi.responses import Response
    from app.models import MoodAnalysis
    from app.services.pdf_service import build_pdf

    record = (
        db.query(MoodAnalysis)
        .filter(MoodAnalysis.id == analysis_id, MoodAnalysis.user_id == current_user.id)
        .first()
    )
    if record is None:
        raise HTTPException(status_code=404, detail="Analysis not found.")
    data = serialize(record)
    data["created_at"] = record.created_at.strftime("%Y-%m-%d %H:%M UTC")
    return Response(
        content=build_pdf(data),
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="moodsense-analysis-{analysis_id}.pdf"'},
    )
