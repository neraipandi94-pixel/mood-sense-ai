"""Analytics endpoints backed entirely by database records."""

from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security.deps import get_current_user
from app.services import analytics_service

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("/overview")
def overview(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return analytics_service.overview(db, current_user)


@router.get("/daily")
def daily(
    start: date | None = None,
    end: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return analytics_service.daily(db, current_user, start, end)


@router.get("/weekly")
def weekly(
    start: date | None = None,
    end: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return analytics_service.weekly(db, current_user, start, end)


@router.get("/monthly")
def monthly(
    start: date | None = None,
    end: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return analytics_service.monthly(db, current_user, start, end)


@router.get("/distribution")
def distribution(
    start: date | None = None,
    end: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return analytics_service.distribution(db, current_user, start, end)
