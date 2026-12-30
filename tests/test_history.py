"""History persistence, search, filter, sort, pagination, saved insights and isolation."""

from app.database import SessionLocal
from app.models import MoodAnalysis


def test_history_crud_and_pagination(client, auth_headers, register_and_login):
    texts = [
        "I am extremely happy today.",
        "I am angry about what happened.",
        "I am afraid of tomorrow.",
        "I lost something very important to me.",
        "Wow, this is unbelievable!",
    ]
    ids = []
    for t in texts:
        ids.append(client.post("/api/analyze", headers=auth_headers, json={"text": t}).json()["id"])

    page1 = client.get("/api/history?page=1&page_size=2", headers=auth_headers).json()
    assert page1["total"] == 5 and page1["pages"] == 3 and len(page1["items"]) == 2
    assert page1["items"][0]["id"] == ids[-1]  # newest first
    page3 = client.get("/api/history?page=3&page_size=2", headers=auth_headers).json()
    assert len(page3["items"]) == 1

    oldest = client.get("/api/history?sort=oldest", headers=auth_headers).json()
    assert oldest["items"][0]["id"] == ids[0]

    search = client.get("/api/history?search=unbelievable", headers=auth_headers).json()
    assert search["total"] == 1 and search["items"][0]["original_text"] == texts[-1]

    emotion = client.get("/api/history?emotion=Angry", headers=auth_headers).json()
    assert emotion["total"] == 1 and emotion["items"][0]["primary_emotion"] == "Angry"

    detail = client.get(f"/api/history/{ids[0]}", headers=auth_headers)
    assert detail.status_code == 200 and detail.json()["id"] == ids[0]

    # Save / feedback
    saved = client.patch(f"/api/history/{ids[0]}/save", headers=auth_headers, json={"saved": True}).json()
    assert saved["saved"] is True
    saved_only = client.get("/api/history?saved=true", headers=auth_headers).json()
    assert saved_only["total"] == 1
    fb = client.post(f"/api/history/{ids[0]}/feedback", headers=auth_headers, json={"correct": True}).json()
    assert fb["feedback"] == 1

    # Isolation
    other, _ = register_and_login(email="iso@example.com", username="isouser")
    assert client.get("/api/history", headers=other).json()["total"] == 0
    assert client.get(f"/api/history/{ids[0]}", headers=other).status_code == 404
    assert client.patch(f"/api/history/{ids[0]}/save", headers=other, json={"saved": False}).status_code == 404
    assert client.delete(f"/api/history/{ids[0]}", headers=other).status_code == 404

    # Delete one then clear all
    assert client.delete(f"/api/history/{ids[0]}", headers=auth_headers).status_code == 200
    assert client.get("/api/history", headers=auth_headers).json()["total"] == 4
    cleared = client.delete("/api/history", headers=auth_headers).json()
    assert cleared["deleted_count"] == 4
    assert client.get("/api/history", headers=auth_headers).json()["total"] == 0


def test_csv_export(client, auth_headers):
    client.post("/api/analyze", headers=auth_headers, json={"text": "I am extremely happy today."})
    csv = client.get("/api/export/csv", headers=auth_headers)
    assert csv.status_code == 200
    assert "text/csv" in csv.headers["content-type"]
    assert "primary_emotion" in csv.text
    assert "I am extremely happy today." in csv.text


def test_deleting_analysis_is_persisted(client, auth_headers):
    r = client.post("/api/analyze", headers=auth_headers, json={"text": "Today was an ordinary day."}).json()
    db = SessionLocal()
    try:
        assert db.get(MoodAnalysis, r["id"]) is not None
    finally:
        db.close()
    client.delete(f"/api/history/{r['id']}", headers=auth_headers)
    db = SessionLocal()
    try:
        assert db.get(MoodAnalysis, r["id"]) is None
    finally:
        db.close()
