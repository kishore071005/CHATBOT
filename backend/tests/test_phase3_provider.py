"""Phase 3 BrainProvider & security tests using httpx.MockTransport (no real keys)."""

import json
import httpx
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.models.schemas import ChatMessage
from app.providers.brain_provider import BrainProvider
from app.providers.errors import (
    ProviderAPIError,
    ProviderAuthError,
    ProviderConfigError,
    ProviderRateLimitError,
)


def _configure_fake_brain(monkeypatch, **overrides) -> None:
    defaults = {
        "CHAT_MODE": "live",
        "BRAIN_API_KEY": "sk-test-fake-key-123456",
        "BRAIN_API_BASE_URL": "https://brain.local.test/v1",
        "BRAIN_CHAT_ENDPOINT": "/chat/completions",
        "BRAIN_MODELS_ENDPOINT": "/models",
        "BRAIN_DEFAULT_MODEL": "brain-fast",
        "BRAIN_AUTH_HEADER": "Authorization",
        "BRAIN_AUTH_SCHEME": "Bearer",
    }
    defaults.update(overrides)
    for k, v in defaults.items():
        monkeypatch.setenv(k, v)


@pytest.mark.anyio
async def test_missing_api_key_raises_config_error(monkeypatch) -> None:
    _configure_fake_brain(monkeypatch, BRAIN_API_KEY="")
    provider = BrainProvider()
    with pytest.raises(ProviderConfigError, match="BRAIN_API_KEY"):
        await provider.generate([ChatMessage(role="user", content="Hi")])


def test_live_route_returns_503_when_unconfigured(monkeypatch) -> None:
    _configure_fake_brain(
        monkeypatch, BRAIN_API_KEY="", BRAIN_API_BASE_URL="https://api.example.com/v1"
    )
    client = TestClient(app)
    res = client.post(
        "/api/chat",
        json={"messages": [{"role": "user", "content": "Hello"}], "stream": False},
    )
    assert res.status_code == 503
    assert "BRAIN_API_KEY" in res.json()["detail"]


@pytest.mark.anyio
async def test_generate_sends_multi_turn_and_parses_reply(monkeypatch) -> None:
    _configure_fake_brain(monkeypatch)
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["auth"] = request.headers.get("Authorization")
        captured["body"] = json.loads(request.content.decode())
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"role": "assistant", "content": "Hello from Brain!"}}
                ]
            },
        )

    provider = BrainProvider(transport=httpx.MockTransport(handler))
    msgs = [
        ChatMessage(role="user", content="Hi"),
        ChatMessage(role="assistant", content="Hey there"),
        ChatMessage(role="user", content="What is 2+2?"),
    ]
    reply = await provider.generate(msgs, temperature=0.3, max_tokens=200)

    assert reply == "Hello from Brain!"
    assert captured["url"] == "https://brain.local.test/v1/chat/completions"
    assert captured["auth"] == "Bearer sk-test-fake-key-123456"
    assert len(captured["body"]["messages"]) == 3
    assert captured["body"]["model"] == "brain-fast"
    assert captured["body"]["temperature"] == 0.3
    assert captured["body"]["max_tokens"] == 200
    assert captured["body"]["stream"] is False


@pytest.mark.anyio
async def test_custom_auth_header_without_scheme(monkeypatch) -> None:
    _configure_fake_brain(
        monkeypatch, BRAIN_AUTH_HEADER="x-api-key", BRAIN_AUTH_SCHEME=""
    )
    captured = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["x_api_key"] = request.headers.get("x-api-key")
        return httpx.Response(200, json={"reply": "Custom schema OK"})

    provider = BrainProvider(transport=httpx.MockTransport(handler))
    reply = await provider.generate([ChatMessage(role="user", content="Ping")])
    assert reply == "Custom schema OK"
    assert captured["x_api_key"] == "sk-test-fake-key-123456"


@pytest.mark.anyio
async def test_stream_parses_sse_chunks(monkeypatch) -> None:
    _configure_fake_brain(monkeypatch)
    sse_payload = (
        'data: {"choices":[{"delta":{"content":"Hello "}}]}\n\n'
        'data: {"choices":[{"delta":{"content":"Kishore!"}}]}\n\n'
        "data: [DONE]\n\n"
    ).encode()

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            headers={"content-type": "text/event-stream"},
            content=sse_payload,
        )

    provider = BrainProvider(transport=httpx.MockTransport(handler))
    chunks = [
        c
        async for c in provider.stream([ChatMessage(role="user", content="Hi")])
    ]
    assert "".join(chunks) == "Hello Kishore!"


@pytest.mark.anyio
async def test_auth_error_redacts_secret_key(monkeypatch) -> None:
    fake_secret = "sk-test-super-secret-999999"
    _configure_fake_brain(monkeypatch, BRAIN_API_KEY=fake_secret)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            401,
            json={"error": {"message": f"Invalid key provided: {fake_secret}"}},
        )

    provider = BrainProvider(transport=httpx.MockTransport(handler))
    with pytest.raises(ProviderAuthError) as exc_info:
        await provider.generate([ChatMessage(role="user", content="Hi")])

    assert fake_secret not in exc_info.value.message
    assert "[REDACTED]" in exc_info.value.message


@pytest.mark.anyio
async def test_rate_limit_includes_retry_after(monkeypatch) -> None:
    _configure_fake_brain(monkeypatch)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(429, headers={"Retry-After": "12"}, json={})

    provider = BrainProvider(transport=httpx.MockTransport(handler))
    with pytest.raises(ProviderRateLimitError, match="12s"):
        await provider.generate([ChatMessage(role="user", content="Hi")])


@pytest.mark.anyio
async def test_server_error_mapped_cleanly(monkeypatch) -> None:
    _configure_fake_brain(monkeypatch)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "upstream crash"})

    provider = BrainProvider(transport=httpx.MockTransport(handler))
    with pytest.raises(ProviderAPIError, match="HTTP 500"):
        await provider.generate([ChatMessage(role="user", content="Hi")])


@pytest.mark.anyio
async def test_test_connection_success_and_failure(monkeypatch) -> None:
    _configure_fake_brain(monkeypatch)

    ok_provider = BrainProvider(
        transport=httpx.MockTransport(
            lambda req: httpx.Response(200, json={"data": []})
        )
    )
    ok, msg = await ok_provider.test_connection()
    assert ok is True
    assert "brain-fast" in msg

    bad_provider = BrainProvider(
        transport=httpx.MockTransport(lambda req: httpx.Response(401, json={}))
    )
    ok2, msg2 = await bad_provider.test_connection()
    assert ok2 is False
    assert "Authentication failed" in msg2
