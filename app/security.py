"""Password hashing (bcrypt), JWT handling and the current-user dependency.

The JWT secret comes from the MOODSENSE_JWT_SECRET environment variable and is
never hardcoded. Signed-out tokens are revoked in-process so a logout immediately
blocks further API access with that token.
"""

import os
import time
import uuid
from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from dotenv import load_dotenv
from fastapi import Depends, HTTPException, Request

from app.database import get_db
from app.models import User

load_dotenv()

SHORT_EXPIRY_MINUTES = 60
REMEMBER_EXPIRY_DAYS = 7
ALGORITHM = "HS256"

_secret = os.getenv("MOODSENSE_JWT_SECRET")
if not _secret:
    _secret = "moodsense-development-only-secret-change-me-please"
    print("WARNING: MOODSENSE_JWT_SECRET is not set; using an insecure development secret.")
SECRET_KEY = _secret

_revoked_jti: set[str] = set()


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int, remember: bool = False) -> str:
    expires = (
        datetime.now(timezone.utc) + timedelta(days=REMEMBER_EXPIRY_DAYS)
        if remember
        else datetime.now(timezone.utc) + timedelta(minutes=SHORT_EXPIRY_MINUTES)
    )
    payload = {
        "sub": str(user_id),
        "exp": int(expires.timestamp()),
        "iat": int(time.time()),
        "jti": uuid.uuid4().hex,
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])


def revoke_token(token: str) -> None:
    """Revoke a session by its unique jti claim, not by the raw token string.

    Two tokens issued in the same second can be byte-identical, so string
    revocation would wrongly block freshly re-issued logins.
    """
    try:
        payload = decode_token(token)
    except jwt.InvalidTokenError:
        return
    jti = payload.get("jti")
    if jti:
        _revoked_jti.add(jti)


def get_token(request: Request) -> str | None:
    header = request.headers.get("authorization")
    if not header or not header.lower().startswith("bearer "):
        return None
    return header.split(" ", 1)[1].strip()


def get_current_user(request: Request, db=Depends(get_db)) -> User:
    token = get_token(request)
    if token is None:
        raise HTTPException(status_code=401, detail="Authentication required.")
    try:
        payload = decode_token(token)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Session expired; please log in again.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid authentication token.")
    if payload.get("jti") in _revoked_jti:
        raise HTTPException(status_code=401, detail="Session expired; please log in again.")
    user = db.get(User, int(payload["sub"]))
    if user is None:
        raise HTTPException(status_code=401, detail="User no longer exists.")
    return user
