from fastapi.testclient import TestClient

from app.main import app


def test_health() -> None:
    client = TestClient(app)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_chat_stream_returns_sse() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/chat",
        json={
            "student_id": "demo",
            "session_id": "demo-session",
            "message": "Can you explain fractions with a small hint?",
            "subject": "math",
            "grade_level": "middle_school",
            "locale": "en",
            "mode": "hint",
        },
    )

    assert response.status_code == 200
    assert "event: token" in response.text
    assert "fractions" in response.text.lower()

