"""Test fixtures — isolated SQLite DB and the real local NLP classifier."""

import os
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TMP = tempfile.mkdtemp(prefix="moodsense_test_")
os.environ["MOODSENSE_DB_URL"] = f"sqlite:///{TMP}/test.db"
os.environ["MOODSENSE_JWT_SECRET"] = "test-secret-only-not-for-production-1234567890"
os.environ["MOODSENSE_AI_BACKEND"] = "local"
os.environ["MOODSENSE_RATE_LIMIT_PER_MINUTE"] = "500"
os.environ["MOODSENSE_EXPOSE_RESET_TOKEN"] = "true"
os.environ["HF_HUB_DISABLE_SYMLINKS_WARNING"] = "1"
os.environ["TOKENIZERS_PARALLELISM"] = "false"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.database import Base, SessionLocal, init_db  # noqa: E402
from app.models import User, UserSettings  # noqa: E402
from app.security.passwords import hash_password  # noqa: E402
from app.security import tokens  # noqa: E402


@pytest.fixture(autouse=True)
def clean_db():
    """Fresh database state per test while keeping the model loaded once."""
    init_db()
    db = SessionLocal()
    try:
        for table in reversed(Base.metadata.sorted_tables):
            db.execute(table.delete())
        db.commit()
    finally:
        db.close()
    tokens._revoked_jti.clear()
    yield


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db():
    init_db()
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture
def register_and_login(client):
    def _make(email="alice@example.com", username="alice", password="StrongPass123", name="Alice Test"):
        r = client.post("/api/auth/register", json={
            "full_name": name, "email": email, "username": username,
            "password": password, "confirm_password": password,
        })
        assert r.status_code == 201, r.text
        login = client.post("/api/auth/login", json={"identifier": email, "password": password})
        assert login.status_code == 200, login.text
        token = login.json()["access_token"]
        return {"Authorization": f"Bearer {token}"}, login.json()["user"]
    return _make


@pytest.fixture
def auth_headers(register_and_login):
    return register_and_login()[0]


@pytest.fixture
def seeded_user(db):
    user = User(
        full_name="Seeded User", username="seeded",
        email="seeded@example.com", password_hash=hash_password("SeededPass123"),
    )
    db.add(user)
    db.flush()
    db.add(UserSettings(user_id=user.id))
    db.commit()
    db.refresh(user)
    return user
