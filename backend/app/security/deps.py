"""FastAPI authentication dependencies."""

import jwt
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.security.tokens import decode_token, get_token, _revoked_jti


def _resolve_user(request: Request, db: Session, required: bool) -> User | None:
    token = get_token(request)
    if token is None:
        if required:
            raise HTTPException(status_code=401, detail="Authentication required.")
        return None
    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Session expired; please log in again.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid authentication token.")
    if payload.get("purpose") != "access":
        raise HTTPException(status_code=401, detail="Invalid token type.")
    user = db.get(User, int(payload["sub"]))
    if user is None:
        raise HTTPException(status_code=401, detail="User no longer exists.")
    if payload.get("pv", 0) != user.password_version:
        raise HTTPException(status_code=401, detail="Session expired; please log in again.")
    if payload.get("jti") in _revoked_jti:
        raise HTTPException(status_code=401, detail="Session expired; please log in again.")
    return user


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    user = _resolve_user(request, db, required=True)
    assert user is not None
    return user


def get_optional_user(request: Request, db: Session = Depends(get_db)) -> User | None:
    return _resolve_user(request, db, required=False)
