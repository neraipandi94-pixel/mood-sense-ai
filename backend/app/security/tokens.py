"""JWT access and password-reset tokens with revocation support."""

import time
import uuid
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Request

from app.config import get_settings

ALGORITHM = "HS256"
_revoked_jti: set[str] = set()


def _secret() -> str:
    return get_settings().jwt_secret


def create_access_token(user_id: int, remember: bool = False, password_version: int = 0) -> str:
    s = get_settings()
    expires = datetime.now(timezone.utc) + (
        timedelta(days=s.remember_expiry_days) if remember else timedelta(minutes=s.jwt_expiry_minutes)
    )
    return jwt.encode(
        {
            "sub": str(user_id),
            "purpose": "access",
            "pv": password_version,
            "exp": int(expires.timestamp()),
            "iat": int(time.time()),
            "jti": uuid.uuid4().hex,
        },
        _secret(),
        algorithm=ALGORITHM,
    )


def create_reset_token(user_id: int, password_version: int = 0) -> str:
    s = get_settings()
    expires = datetime.now(timezone.utc) + timedelta(minutes=s.reset_expiry_minutes)
    return jwt.encode(
        {
            "sub": str(user_id),
            "purpose": "reset",
            "pv": password_version,
            "exp": int(expires.timestamp()),
            "iat": int(time.time()),
            "jti": uuid.uuid4().hex,
        },
        _secret(),
        algorithm=ALGORITHM,
    )


def decode_token(token: str) -> dict:
    return jwt.decode(token, _secret(), algorithms=[ALGORITHM])


def revoke_token(token: str) -> None:
    try:
        jti = decode_token(token).get("jti")
    except jwt.InvalidTokenError:
        return
    if jti:
        _revoked_jti.add(jti)


def get_token(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        return None
    return header.split(" ", 1)[1].strip()
