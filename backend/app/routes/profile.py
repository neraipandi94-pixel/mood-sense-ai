"""Profile and user settings endpoints."""

import json

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MoodAnalysis, User, UserSettings
from app.schemas.profile import ProfileUpdate, SettingsOut, SettingsUpdate
from app.security.deps import get_current_user
from app.security.passwords import hash_password, verify_password

router = APIRouter(prefix="/api", tags=["profile"])


def _settings_record(db: Session, user: User) -> UserSettings:
    settings = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if settings is None:
        settings = UserSettings(user_id=user.id)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


def _settings_out(settings: UserSettings) -> dict:
    try:
        prefs = json.loads(settings.notification_preferences)
    except (ValueError, TypeError):
        prefs = {"insights": True, "product": False}
    return {
        "id": settings.id,
        "theme": settings.theme,
        "notification_preferences": prefs,
        "language": settings.language,
        "created_at": settings.created_at,
        "updated_at": settings.updated_at,
    }


def _profile_out(user: User, db: Session) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "username": user.username,
        "email": user.email,
        "theme": _settings_record(db, user).theme,
        "created_at": user.created_at,
    }


@router.get("/profile")
def get_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _profile_out(current_user, db)


@router.put("/profile")
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.email is not None:
        email = payload.email.strip().lower()
        if email != current_user.email and db.query(User).filter(User.email == email).first():
            raise HTTPException(status_code=409, detail="Another account uses this email.")
        current_user.email = email
    if payload.new_password is not None:
        if not payload.current_password or not verify_password(payload.current_password, current_user.password_hash):
            raise HTTPException(status_code=400, detail="Current password is incorrect.")
        current_user.password_hash = hash_password(payload.new_password)
        current_user.password_version += 1
    db.commit()
    db.refresh(current_user)
    return _profile_out(current_user, db)


@router.get("/settings", response_model=SettingsOut)
def get_settings(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _settings_out(_settings_record(db, current_user))


@router.put("/settings", response_model=SettingsOut)
def update_settings(
    payload: SettingsUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    record = _settings_record(db, current_user)
    if payload.theme is not None:
        record.theme = payload.theme
    if payload.language is not None:
        record.language = payload.language
    if payload.notification_preferences is not None:
        record.notification_preferences = json.dumps(payload.notification_preferences.model_dump())
    db.commit()
    db.refresh(record)
    return _settings_out(record)


@router.delete("/profile")
def delete_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    count = (
        db.query(MoodAnalysis)
        .filter_by(user_id=current_user.id)
        .delete(synchronize_session=False)
    )
    db.delete(current_user)
    db.commit()
    return {"message": "Account and all analyses deleted.", "deleted_analyses": count}
