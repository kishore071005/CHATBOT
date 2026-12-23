"""Phase 6 edge-case & end-to-end integration tests."""

import httpx
import pytest
from fastapi.testclient import TestClient
from app.config import settings
from app.database import init_db
from app.main import app
from app.models.schemas import ChatMessage
from app.providers.brain_provider import BrainProvider
from app.providers.errors import ProviderAPIError
from app.services.history_service import HistoryService


def _fake_env(monkeypatch, tmp_path) -> None:
    db_path = tmp_path / "phase6_e2e.db"
    monkeypatch.setattr(settings, "database_path", db_path)
    monkeypatch.setenv("CHAT_MODE", "live")
    monkeypatch.setenv("BRAIN_API_KEY", "sk-test-e2e-key-12345")
    monkeypatch.setenv("BRAIN_API_BASE_URL", "https://brain.local.test/v1")
    monkeypatch.setenv("BRAIN_DEFAULT_MODEL", "brain-e2e")
    init_db(db_path)


@pytest.mark.anyio
async def test_long_streaming_response_and_persistence(monkeypatch, tmp_path) -> None:
    _fake_env(monkeypatch, tmp_path)
    chunk_text = "word " * 400
    sse_bytes = (
        f'data: {{"choices":[{{"delta":{{"content":"{chunk_text}"}}}}]}}\n\n'
        "data: [DONE]\n\n"
    ).encode()

    provider = BrainProvider(
        transport=httpx.MockTransport(
            lambda req: httpx.Response(
                200,
                headers={"content-type": "text/event-stream"},
                content=sse_bytes,
            )
        )
    )
    chunks = [
        c async for c in provider.stream([ChatMessage(role="user", content="Write a long essay")])
    ]
    full_reply = "".join(chunks)
    assert len(full_reply) >= 1900

    # Verify SQLite stores long responses intact
    history = HistoryService(tmp_path / "phase6_e2e.db")
    cid = history.create_conversation("Long Reply Test")["id"]
    history.add_message(cid, role="user", content="Write a long essay")
    history.add_message(cid, role="assistant", content=full_reply, model="brain-e2e")

    loaded = history.get_conversation(cid)
    assert loaded is not None
    assert loaded["messages"][1]["content"] == full_reply


@pytest.mark.anyio
async def test_timeout_and_404_and_invalid_json(monkeypatch, tmp_path) -> None:
    _fake_env(monkeypatch, tmp_path)

    def timeout_handler(req: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timed out", request=req)

    timeout_provider = BrainProvider(transport=httpx.MockTransport(timeout_handler))
    with pytest.raises(ProviderAPIError, match="timed out"):
        await timeout_provider.generate([ChatMessage(role="user", content="Hi")])

    not_found_provider = BrainProvider(
        transport=httpx.MockTransport(lambda req: httpx.Response(404, json={}))
    )
    with pytest.raises(ProviderAPIError, match="404"):
        await not_found_provider.generate([ChatMessage(role="user", content="Hi")])

    bad_json_provider = BrainProvider(
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, text="<html>not json</html>")
        )
    )
    with pytest.raises(ProviderAPIError, match="invalid JSON"):
        await bad_json_provider.generate([ChatMessage(role="user", content="Hi")])


def test_streaming_error_event_when_unconfigured(monkeypatch, tmp_path) -> None:
    _fake_env(monkeypatch, tmp_path)
    monkeypatch.setenv("BRAIN_API_KEY", "")
    client = TestClient(app)

    with client.stream(
        "POST",
        "/api/chat",
        json={"messages": [{"role": "user", "content": "Hello"}], "stream": True},
    ) as resp:
        assert resp.status_code == 200
        body = "".join(resp.iter_text())
        assert '"error":' in body
        assert "BRAIN_API_KEY" in body


def test_missing_conversation_ids_return_404(monkeypatch, tmp_path) -> None:
    _fake_env(monkeypatch, tmp_path)
    client = TestClient(app)
    fake_id = "does-not-exist-123"

    assert client.get(f"/api/conversations/{fake_id}").status_code == 404
    assert (
        client.patch(f"/api/conversations/{fake_id}", json={"title": "Nope"}).status_code
        == 404
    )
    assert client.delete(f"/api/conversations/{fake_id}").status_code == 404
    assert (
        client.post(
            "/api/chat",
            json={
                "conversation_id": fake_id,
                "messages": [{"role": "user", "content": "Hi"}],
                "stream": False,
            },
        ).status_code
        == 404
    )
