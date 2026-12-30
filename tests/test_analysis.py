"""Real inference, structured output, validation, PDF and error handling."""

import pytest

TEST_INPUTS = [
    "I am extremely happy today.",
    "I lost something very important to me.",
    "I am angry about what happened.",
    "I am afraid of tomorrow.",
    "Wow, this is unbelievable!",
    "I love spending time with my family.",
    "Today was an ordinary day.",
    "I feel completely exhausted and bored.",
]

REQUIRED_KEYS = {
    "id", "original_text", "primary_emotion", "secondary_emotion", "confidence",
    "emotion_probabilities", "intensity", "keywords", "explanation", "suggestions",
    "uncertainty_warning", "model_name", "saved", "feedback", "created_at",
}


@pytest.mark.parametrize("text", TEST_INPUTS)
def test_eight_inputs_structure_and_real_prediction(client, auth_headers, text):
    r = client.post("/api/analyze", headers=auth_headers, json={"text": text})
    assert r.status_code == 201, r.text
    d = r.json()
    assert REQUIRED_KEYS.issubset(d)
    assert d["original_text"] == text
    assert d["primary_emotion"] in d["emotion_probabilities"]
    assert 0 < d["confidence"] <= 1
    assert abs(d["confidence"] - d["emotion_probabilities"][d["primary_emotion"]]) < 0.001
    assert abs(sum(d["emotion_probabilities"].values()) - 1.0) < 0.01
    assert d["intensity"] in ("Low", "Medium", "High")
    assert isinstance(d["keywords"], list) and isinstance(d["suggestions"], list)
    assert len(d["explanation"]) > 20
    assert isinstance(d["uncertainty_warning"], bool)
    assert d["model_name"] == "local-tfidf-logistic-regression-v2"
    assert d["saved"] is False and d["feedback"] is None


def test_probabilities_are_model_derived_not_hardcoded(client, auth_headers):
    a = client.post("/api/analyze", headers=auth_headers, json={"text": "I am extremely happy today."}).json()
    b = client.post("/api/analyze", headers=auth_headers, json={"text": "I lost something very important to me."}).json()
    assert a["emotion_probabilities"] != b["emotion_probabilities"]
    assert a["primary_emotion"] != b["primary_emotion"]


def test_low_confidence_and_uncertainty(client, auth_headers):
    r = client.post("/api/analyze", headers=auth_headers, json={"text": "ok"})
    assert r.status_code == 201
    assert r.json()["uncertainty_warning"] is True


def test_invalid_inputs(client, auth_headers):
    assert client.post("/api/analyze", headers=auth_headers, json={"text": "   "}).status_code == 422
    assert client.post("/api/analyze", headers=auth_headers, json={"text": "a" * 1001}).status_code == 422
    assert client.post("/api/analyze", headers=auth_headers, json={"text": "今はとても晴天です"}).status_code == 400


def test_get_analysis_and_ownership(client, auth_headers, register_and_login):
    created = client.post("/api/analyze", headers=auth_headers, json={"text": "I am angry about what happened."}).json()
    assert client.get(f"/api/analyze/{created['id']}", headers=auth_headers).json()["id"] == created["id"]
    other, _ = register_and_login(email="other@example.com", username="otheruser")
    assert client.get(f"/api/analyze/{created['id']}", headers=other).status_code == 404
    assert client.get("/api/analyze/999999", headers=auth_headers).status_code == 404


def test_pdf_export(client, auth_headers):
    created = client.post("/api/analyze", headers=auth_headers, json={"text": "I am extremely happy today."}).json()
    pdf = client.get(f"/api/analyze/{created['id']}/pdf", headers=auth_headers)
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")


def test_model_info_and_health(client):
    info = client.get("/api/model/info").json()
    assert info["ready"] is True
    assert len(info["labels"]) == 10
    health = client.get("/api/health").json()
    assert health["status"] == "ok"
    assert health["ai_ready"] is True
