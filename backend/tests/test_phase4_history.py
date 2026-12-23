"""Phase 4 SQLite persistence & conversation history tests."""

from fastapi.testclient import TestClient
from app.config import settings
from app.database import init_db
from app.main import app
from app.services.history_service import HistoryService


def _use_temp_db(monkeypatch, tmp_path):
    db_path = tmp_path / "kishore_test.db"
    monkeypatch.setattr(settings, "database_path", db_path)
    monkeypatch.setenv("CHAT_MODE", "mock")
    init_db(db_path)
    return db_path


def test_conversation_crud_and_cascade(monkeypatch, tmp_path) -> None:
    db_path = _use_temp_db(monkeypatch, tmp_path)
    svc = HistoryService(db_path)

    client = TestClient(app)

    # Create
    res = client.post("/api/conversations", json={"title": "First Chat"})
    assert res.status_code == 201
    conv = res.json()
    conv_id = conv["id"]
    assert conv["title"] == "First Chat"

    # Rename
    ren = client.patch(f"/api/conversations/{conv_id}", json={"title": "Renamed Chat"})
    assert ren.status_code == 200
    assert ren.json()["title"] == "Renamed Chat"

    # Add a message directly and verify retrieval with timestamp
    svc.add_message(conv_id, role="user", content="Remember SQLite!")
    detail = client.get(f"/api/conversations/{conv_id}")
    assert detail.status_code == 200
    assert len(detail.json()["messages"]) == 1
    assert detail.json()["messages"][0]["created_at"]

    # Delete cascades messages
    deleted = client.delete(f"/api/conversations/{conv_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/conversations/{conv_id}").status_code == 404


def test_search_by_title_and_message_content(monkeypatch, tmp_path) -> None:
    _use_temp_db(monkeypatch, tmp_path)
    client = TestClient(app)

    c1 = client.post("/api/conversations", json={"title": "Decorators Guide"}).json()["id"]
    c2 = client.post("/api/conversations", json={"title": "Cooking Ideas"}).json()["id"]

    client.post(
        "/api/chat",
        json={
            "conversation_id": c2,
            "messages": [{"role": "user", "content": "How to make crispy masala dosa?"}],
            "stream": False,
        },
    )

    by_title = client.get("/api/conversations?q=Decorators").json()
    assert len(by_title) == 1
    assert by_title[0]["id"] == c1

    by_content = client.get("/api/conversations?q=masala%20dosa").json()
    assert len(by_content) == 1
    assert by_content[0]["id"] == c2


def test_auto_save_auto_title_regenerate_and_restart(monkeypatch, tmp_path) -> None:
    db_path = _use_temp_db(monkeypatch, tmp_path)
    client = TestClient(app)

    conv_id = client.post("/api/conversations", json={"title": "New Chat"}).json()["id"]

    # Streaming chat saves both user prompt & assistant reply, and auto-titles
    with client.stream(
        "POST",
        "/api/chat",
        json={
            "conversation_id": conv_id,
            "messages": [{"role": "user", "content": "Explain FastAPI lifespan hooks"}],
            "stream": True,
        },
    ) as resp:
        assert resp.status_code == 200
        body = "".join(resp.iter_text())
        assert '"done": true' in body

    detail = client.get(f"/api/conversations/{conv_id}").json()
    assert detail["title"].startswith("Explain FastAPI lifespan")
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant"]

    # Regenerate replaces only the last assistant message
    regen = client.post(
        "/api/chat",
        json={
            "conversation_id": conv_id,
            "regenerate": True,
            "messages": [{"role": "user", "content": "Explain FastAPI lifespan hooks"}],
            "stream": False,
        },
    )
    assert regen.status_code == 200

    # Simulate restart by re-initializing DB handle against the same file
    init_db(db_path)
    after_restart = HistoryService(db_path).get_conversation(conv_id)
    assert after_restart is not None
    assert [m["role"] for m in after_restart["messages"]] == ["user", "assistant"]
