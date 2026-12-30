"""Analytics accuracy — every number derives from stored records."""

from datetime import date


def test_empty_analytics(client, auth_headers):
    o = client.get("/api/analytics/overview", headers=auth_headers).json()
    assert o["total_analyses"] == 0
    assert o["most_detected_emotion"] is None
    assert o["average_confidence"] is None
    assert sum(o["confidence_distribution"].values()) == 0
    assert sum(o["emotion_category_distribution"].values()) == 0
    for path in ("/api/analytics/daily", "/api/analytics/weekly", "/api/analytics/monthly", "/api/analytics/distribution"):
        d = client.get(path, headers=auth_headers).json()
        assert d["total"] == 0


def test_analytics_match_database(client, auth_headers):
    samples = [
        "I am extremely happy today.",
        "I am extremely happy today.",
        "I am angry about what happened.",
        "I am afraid of tomorrow.",
    ]
    records = [client.post("/api/analyze", headers=auth_headers, json={"text": t}).json() for t in samples]
    client.patch(f"/api/history/{records[0]['id']}/save", headers=auth_headers, json={"saved": True})

    o = client.get("/api/analytics/overview", headers=auth_headers).json()
    assert o["total_analyses"] == 4
    assert o["saved_count"] == 1
    assert o["analyses_today"] == 4
    assert o["most_detected_emotion"] == max(
        [r["primary_emotion"] for r in records],
        key=[r["primary_emotion"] for r in records].count,
    )
    assert abs(o["average_confidence"] - sum(r["confidence"] for r in records) / 4) < 0.001
    assert sum(o["confidence_distribution"].values()) == 4
    assert sum(o["emotion_category_distribution"].values()) == 4
    assert len(o["recent_analyses"]) == 4

    today = date.today().isoformat()
    daily = client.get("/api/analytics/daily", headers=auth_headers).json()
    assert daily["total"] == 4
    assert sum(p["count"] for p in daily["points"]) == 4
    assert sum(p["count"] for p in daily["points"] if p["label"] == today) == 4

    weekly = client.get("/api/analytics/weekly", headers=auth_headers).json()
    assert weekly["total"] == 4
    monthly = client.get("/api/analytics/monthly", headers=auth_headers).json()
    assert monthly["total"] == 4
    dist = client.get("/api/analytics/distribution", headers=auth_headers).json()
    assert dist["total"] == 4
    assert sum(dist["counts"].values()) == 4


def test_date_range_filter(client, auth_headers):
    client.post("/api/analyze", headers=auth_headers, json={"text": "I am extremely happy today."})
    future = (date.today().toordinal() + 10)
    from datetime import date as D
    assert client.get(f"/api/analytics/daily?start={D.fromordinal(future).isoformat()}", headers=auth_headers).json()["total"] == 0
