"""Phase 2 & mock-mode backend API tests."""

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint(monkeypatch) -> None:
    monkeypatch.setenv("CHAT_MODE", "mock")
    response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["app_name"] == "Kishore"
    assert data["chat_mode"] == "mock"
    assert "api_configured" in data
    assert "default_model" in data


def test_mock_chat_non_streaming(monkeypatch) -> None:
    monkeypatch.setenv("CHAT_MODE", "mock")
    response = client.post(
        "/api/chat",
        json={
            "messages": [{"role": "user", "content": "Explain Python functions"}],
            "stream": False,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["role"] == "assistant"
    assert data["mode"] == "mock"
    assert "Kishore" in data["content"]
    assert "```python" in data["content"]


def test_mock_chat_streaming(monkeypatch) -> None:
    monkeypatch.setenv("CHAT_MODE", "mock")
    with client.stream(
        "POST",
        "/api/chat",
        json={
            "messages": [{"role": "user", "content": "Hello"}],
            "stream": True,
        },
    ) as response:
        assert response.status_code == 200
        body = "".join(response.iter_text())
        assert "data: " in body
        assert '"done": true' in body


def test_empty_messages_rejected() -> None:
    response = client.post("/api/chat", json={"messages": [], "stream": False})
    assert response.status_code == 422
