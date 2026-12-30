"""Profile management: view, update (including password), delete account."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Analysis, User
from app.schemas import ProfileUpdate, UserOut
from app.security import (
    get_current_user,
    get_token,
    hash_password,
    revoke_token,
    verify_password,
)

router = APIRouter(prefix="/api/profile", tags=["profile"])


@router.get("")
def get_profile(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user).model_dump(mode="json")


@router.put("")
def update_profile(
    payload: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.email is not None:
        email = payload.email.strip().lower()
        if email != current_user.email:
            existing = db.query(User).filter(User.email == email).first()
            if existing is not None:
                raise HTTPException(status_code=409, detail="Another account already uses this email.")
        current_user.email = email
    if payload.theme is not None:
        current_user.theme = payload.theme
    if payload.new_password is not None:
        if not payload.current_password or not verify_password(
            payload.current_password, current_user.password_hash
        ):
            raise HTTPException(status_code=400, detail="Current password is incorrect.")
        current_user.password_hash = hash_password(payload.new_password)
    db.commit()
    db.refresh(current_user)
    return UserOut.model_validate(current_user).model_dump(mode="json")


@router.delete("")
def delete_profile(
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    token = get_token(request)
    if token:
        revoke_token(token)
    analyses_deleted = (
        db.query(Analysis)
        .filter(Analysis.user_id == current_user.id)
        .delete(synchronize_session=False)
    )
    user_id = current_user.id
    db.delete(current_user)
    db.commit()
    return {
        "message": "Account deleted.",
        "deleted_user_id": user_id,
        "deleted_analyses": analyses_deleted,
    }
