"""Authentication endpoints: register, login, me, logout."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.schemas import LoginRequest, RegisterRequest, UserOut
from app.security import (
    create_access_token,
    get_current_user,
    get_token,
    hash_password,
    revoke_token,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _token_response(user: User, remember: bool) -> dict:
    token = create_access_token(user.id, remember=remember)
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": UserOut.model_validate(user).model_dump(mode="json"),
    }


@router.post("/register", status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"message": "Registration successful. You can now log in.", "user": UserOut.model_validate(user).model_dump(mode="json")}


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    return _token_response(user, payload.remember)


@router.get("/me")
def me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user).model_dump(mode="json")


@router.post("/logout")
def logout(request: Request):
    token = get_token(request)
    if token:
        revoke_token(token)
    return {"message": "Logged out successfully."}
