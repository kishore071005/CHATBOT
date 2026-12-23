"""Phase 5 settings persistence, masked key security, and clear-history tests."""

from fastapi.testclient import TestClient
from app.config import settings
from app.database import init_db
from app.main import app
from app.routes import settings as settings_route
from app.services.history_service import HistoryService
from app.services.settings_service import SettingsService


def _setup_isolated(monkeypatch, tmp_path):
    db_path = tmp_path / "kishore_settings.db"
    env_path = tmp_path / ".env"
    monkeypatch.setattr(settings, "database_path", db_path)
    monkeypatch.setattr(settings_route, "settings_service", SettingsService(db_path, env_path))
    monkeypatch.setattr(settings_route, "history_service", HistoryService(db_path))
    init_db(db_path)
    return db_path, env_path


def test_settings_update_persists_and_never_exposes_raw_key(monkeypatch, tmp_path) -> None:
    db_path, env_path = _setup_isolated(monkeypatch, tmp_path)
    fake_key = "sk-test-phase5-secret-9876"
    monkeypatch.setenv("BRAIN_API_KEY", "")
    monkeypatch.setenv("BRAIN_API_BASE_URL", "https://api.example.com/v1")
    monkeypatch.setenv("CHAT_MODE", "mock")

    client = TestClient(app)

    res = client.put(
        "/api/settings",
        json={
            "model": "brain-pro",
            "temperature": 0.4,
            "max_tokens": 2048,
            "theme": "light",
            "chat_mode": "live",
            "brain_api_base_url": "https://brain.example.org/v1",
            "brain_api_key": fake_key,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert fake_key not in res.text
    assert body["model"] == "brain-pro"
    assert body["temperature"] == 0.4
    assert body["max_tokens"] == 2048
    assert body["theme"] == "light"
    assert body["api_configured"] is True
    assert body["masked_api_key"] == "sk-t••••9876"
    assert env_path.exists()
    assert f"BRAIN_API_KEY={fake_key}" in env_path.read_text(encoding="utf-8")

    # Reload from SQLite directly to verify persistence
    reloaded = SettingsService(db_path, env_path).get_settings()
    assert reloaded["model"] == "brain-pro"
    assert reloaded["temperature"] == 0.4
    assert reloaded["theme"] == "light"


def test_invalid_settings_rejected(monkeypatch, tmp_path) -> None:
    _setup_isolated(monkeypatch, tmp_path)
    client = TestClient(app)
    res = client.put("/api/settings", json={"temperature": 5.0})
    assert res.status_code == 422


def test_clear_all_conversations(monkeypatch, tmp_path) -> None:
    db_path, _ = _setup_isolated(monkeypatch, tmp_path)
    history = HistoryService(db_path)
    c1 = history.create_conversation("One")["id"]
    c2 = history.create_conversation("Two")["id"]
    history.add_message(c1, role="user", content="Hello")
    history.add_message(c2, role="user", content="World")

    client = TestClient(app)
    res = client.delete("/api/conversations")
    assert res.status_code == 200
    assert res.json()["cleared_count"] == 2
    assert history.list_conversations() == []
