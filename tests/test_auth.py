"""Authentication, validation, password reset and isolation tests."""

from app.database import SessionLocal
from app.models import User


def test_register_validation(client):
    payload = {
        "full_name": "Bob", "email": "bob@example.com", "username": "bob_1",
        "password": "short", "confirm_password": "short",
    }
    r = client.post("/api/auth/register", json=payload)
    assert r.status_code == 422
    payload["password"] = "StrongPass123"
    payload["confirm_password"] = "Different123"
    r = client.post("/api/auth/register", json=payload)
    assert r.status_code == 422
    assert "match" in r.json()["detail"].lower()
    payload["confirm_password"] = "StrongPass123"
    payload["username"] = "a!"
    r = client.post("/api/auth/register", json=payload)
    assert r.status_code == 422


def test_register_login_me_logout(client):
    r = client.post("/api/auth/register", json={
        "full_name": "Alice Example", "email": "alice@example.com", "username": "alice",
        "password": "StrongPass123", "confirm_password": "StrongPass123",
    })
    assert r.status_code == 201
    assert r.json()["user"]["username"] == "alice"

    for ident in ("alice@example.com", "alice"):
        login = client.post("/api/auth/login", json={"identifier": ident, "password": "StrongPass123"})
        assert login.status_code == 200
        assert login.json()["token_type"] == "bearer"

    bad = client.post("/api/auth/login", json={"identifier": "alice", "password": "WrongPassword1"})
    assert bad.status_code == 401

    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alice@example.com"

    assert client.post("/api/auth/logout", headers=headers).status_code == 200
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_duplicate_accounts(client):
    body = {
        "full_name": "Dup User", "email": "dup@example.com", "username": "dupuser",
        "password": "StrongPass123", "confirm_password": "StrongPass123",
    }
    assert client.post("/api/auth/register", json=body).status_code == 201
    assert client.post("/api/auth/register", json=body).status_code == 409
    body["email"] = "other@example.com"
    assert client.post("/api/auth/register", json=body).status_code == 409


def test_forgot_and_reset_password_invalidates_tokens(client, register_and_login):
    headers, user = register_and_login(email="reset@example.com", username="resetter")
    old_token = headers["Authorization"]

    unknown = client.post("/api/auth/forgot-password", json={"email": "nobody@example.com"})
    assert unknown.status_code == 200
    assert "reset_token" not in unknown.json()

    forgot = client.post("/api/auth/forgot-password", json={"email": "reset@example.com"})
    assert forgot.status_code == 200
    token = forgot.json()["reset_token"]

    bad = client.post("/api/auth/reset-password", json={"token": "not-a-valid-token-12345", "password": "NewStrongPass1", "confirm_password": "NewStrongPass1"})
    assert bad.status_code == 400

    ok = client.post("/api/auth/reset-password", json={"token": token, "password": "NewStrongPass1", "confirm_password": "NewStrongPass1"})
    assert ok.status_code == 200
    assert client.get("/api/auth/me", headers=old_token).status_code == 401
    assert client.post("/api/auth/reset-password", json={"token": token, "password": "AnotherPass12", "confirm_password": "AnotherPass12"}).status_code == 400
    assert client.post("/api/auth/login", json={"identifier": "reset@example.com", "password": "NewStrongPass1"}).status_code == 200


def test_unauthenticated_access(client):
    for path in ("/api/history", "/api/analytics/overview", "/api/profile", "/api/settings"):
        assert client.get(path).status_code == 401
    assert client.post("/api/analyze", json={"text": "I am happy"}).status_code == 401
    assert client.get("/api/model/info").status_code == 200


def test_password_is_hashed(client, register_and_login):
    register_and_login(email="hash@example.com", username="hashuser")
    db = SessionLocal()
    try:
        u = db.query(User).filter(User.email == "hash@example.com").one()
        assert u.password_hash != "StrongPass123"
        assert u.password_hash.startswith("$2b$") or u.password_hash.startswith("$2a$")
    finally:
        db.close()
