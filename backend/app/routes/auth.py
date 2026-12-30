"""Authentication endpoints."""

import logging
import jwt
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import User
from app.models.settings import UserSettings
from app.schemas.auth import (
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserOut,
)
from app.security.passwords import hash_password, verify_password
from app.security.tokens import create_access_token, create_reset_token, decode_token, get_token, revoke_token

logger = logging.getLogger("moodsense.auth")
router = APIRouter(prefix="/api/auth", tags=["authentication"])


def _user_out(user: User) -> dict:
    theme = user.settings.theme if user.settings else "dark"
    data = UserOut.model_validate(user).model_dump(mode="json")
    data["theme"] = theme
    return data


def _token_response(user: User, remember: bool = False) -> dict:
    return TokenResponse(
        access_token=create_access_token(user.id, remember=remember, password_version=user.password_version),
        user=_user_out(user),
    ).model_dump()


@router.post("/register", status_code=201)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    username = payload.username.strip().lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    if db.query(User).filter(User.username == username).first():
        raise HTTPException(status_code=409, detail="This username is already taken.")

    user = User(
        full_name=payload.full_name.strip(),
        email=email,
        username=username,
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.flush()
    db.add(UserSettings(user_id=user.id))
    db.commit()
    db.refresh(user)
    logger.info("Registered user_id=%s", user.id)
    return {"message": "Account created. You can now log in.", "user": _user_out(user)}


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    identifier = payload.identifier.strip().lower()
    user = (
        db.query(User).filter(User.email == identifier).first()
        or db.query(User).filter(User.username == identifier).first()
    )
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email/username or password.")
    logger.info("Login user_id=%s", user.id)
    return _token_response(user, remember=payload.remember)


@router.get("/me")
def me(request: Request, db: Session = Depends(get_db)):
    from app.security.deps import get_current_user

    user = get_current_user(request, db)
    return _user_out(user)


@router.post("/logout")
def logout(request: Request):
    token = get_token(request)
    if token:
        revoke_token(token)
    return {"message": "Logged out successfully."}


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Issue a time-limited reset token. Always returns the same message to avoid enumeration."""
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email).first()
    response = {
        "message": "If an account exists for that email, a password reset link has been issued."
    }
    if user is not None:
        token = create_reset_token(user.id, password_version=user.password_version)
        logger.info("Password reset requested for user_id=%s", user.id)
        # In production integrate an email provider here; never log the token.
        if get_settings().expose_reset_token:
            response["reset_token"] = token
            response["demo_note"] = "Development mode: token returned directly (no SMTP configured)."
    return response


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    try:
        claims = decode_token(payload.token.strip())
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=400, detail="Reset link has expired. Request a new one.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=400, detail="Invalid reset token.")
    if claims.get("purpose") != "reset":
        raise HTTPException(status_code=400, detail="Invalid reset token.")

    user = db.get(User, int(claims["sub"]))
    if user is None or claims.get("pv", 0) != user.password_version:
        raise HTTPException(status_code=400, detail="This reset link is no longer valid.")

    user.password_hash = hash_password(payload.password)
    user.password_version += 1  # invalidates all existing access & reset tokens
    db.commit()
    logger.info("Password reset completed for user_id=%s", user.id)
    return {"message": "Password updated. Please log in with your new password."}
