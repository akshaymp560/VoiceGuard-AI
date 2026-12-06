from fastapi.testclient import TestClient

from voiceguard.api import app


def test_health_endpoint():
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_analyze_endpoint():
    response = TestClient(app).post("/analyze", json={"conversation_id": "api-test", "turns": [{"speaker": "agent", "text": "Never share your OTP"}]})
    assert response.status_code == 200
    assert response.json()["conversation_id"] == "api-test"

