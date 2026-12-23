"""Configurable Brain API provider adapter.

Reads endpoint, model, auth header, and API key from local environment (.env).
Never logs headers or raw API credentials.
"""

import json
from typing import AsyncIterator
import httpx
from app.config import settings
from app.models.schemas import ChatMessage
from app.providers.base import BaseLLMProvider
from app.providers.errors import (
    ProviderAPIError,
    ProviderAuthError,
    ProviderConfigError,
    ProviderRateLimitError,
    redact_secret,
)


class BrainProvider(BaseLLMProvider):
    """HTTP adapter for the configured Brain AI API provider."""

    def __init__(self, transport: httpx.AsyncBaseTransport | None = None) -> None:
        # Optional transport injection makes unit testing clean without network calls
        self._transport = transport

    def _require_config(self) -> tuple[str, str, str]:
        api_key = settings.brain_api_key
        base_url = settings.brain_api_base_url

        if not settings.has_api_key:
            raise ProviderConfigError(
                "Brain API key is not configured. Copy .env.example to .env and set "
                "BRAIN_API_KEY locally (never commit .env)."
            )
        if not settings.has_base_url:
            raise ProviderConfigError(
                "Brain API base URL is not configured. Set BRAIN_API_BASE_URL in your "
                "local .env file using your provider's documentation."
            )
        return api_key, base_url, settings.brain_default_model

    def _build_headers(self, api_key: str) -> dict[str, str]:
        header_name = settings.brain_auth_header or "Authorization"
        scheme = settings.brain_auth_scheme
        auth_value = f"{scheme} {api_key}" if scheme else api_key
        return {
            "Content-Type": "application/json",
            header_name: auth_value,
        }

    def _build_payload(
        self,
        messages: list[ChatMessage],
        model: str | None,
        temperature: float,
        max_tokens: int,
        stream: bool,
    ) -> dict:
        chosen_model = (model or "").strip() or settings.brain_default_model
        return {
            "model": chosen_model,
            "messages": [{"role": m.role, "content": m.content} for m in messages],
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": stream,
        }

    def _map_http_error(self, response: httpx.Response, api_key: str) -> None:
        status = response.status_code
        raw_text = ""
        try:
            body = response.json()
            if isinstance(body, dict):
                err = body.get("error")
                if isinstance(err, dict):
                    raw_text = str(err.get("message") or "")
                elif isinstance(err, str):
                    raw_text = err
                else:
                    raw_text = str(body.get("detail") or body.get("message") or "")
        except Exception:
            raw_text = response.text[:240]

        safe_detail = redact_secret(raw_text.strip(), api_key)

        if status in (401, 403):
            msg = "Authentication failed. Please check your BRAIN_API_KEY in .env."
            if safe_detail:
                msg = f"{msg} ({safe_detail})"
            raise ProviderAuthError(msg)

        if status == 429:
            retry_after = response.headers.get("Retry-After")
            msg = "Rate limit exceeded by the Brain API provider."
            if retry_after:
                msg += f" Please retry after {retry_after}s."
            raise ProviderRateLimitError(msg, retry_after=retry_after)

        if status == 404:
            raise ProviderAPIError(
                "Brain API endpoint or model was not found (404). Verify "
                "BRAIN_API_BASE_URL, BRAIN_CHAT_ENDPOINT, and BRAIN_DEFAULT_MODEL.",
                status_code=502,
            )

        msg = f"Brain API returned HTTP {status}."
        if safe_detail:
            msg = f"{msg} {safe_detail}"
        raise ProviderAPIError(msg, status_code=502 if status >= 500 else 400)

    def _extract_content(self, data: dict) -> str:
        """Extract assistant text from standard OpenAI-compatible JSON."""
        choices = data.get("choices")
        if isinstance(choices, list) and choices:
            message = choices[0].get("message") or {}
            content = message.get("content")
            if isinstance(content, str):
                return content
        # Simple fallback for custom single-field providers
        for field in ("content", "output_text", "reply", "text"):
            if isinstance(data.get(field), str):
                return data[field]
        raise ProviderAPIError(
            "Unexpected response format from Brain API. Please confirm the provider "
            "documentation so the adapter can match its JSON schema."
        )

    def _client(self) -> httpx.AsyncClient:
        return httpx.AsyncClient(
            timeout=settings.brain_api_timeout,
            transport=self._transport,
        )

    async def generate(
        self,
        messages: list[ChatMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        api_key, base_url, _ = self._require_config()
        url = f"{base_url}{settings.brain_chat_endpoint}"
        headers = self._build_headers(api_key)
        payload = self._build_payload(
            messages, model, temperature, max_tokens, stream=False
        )

        try:
            async with self._client() as client:
                response = await client.post(url, headers=headers, json=payload)
        except httpx.TimeoutException:
            raise ProviderAPIError(
                "Request to Brain API timed out. Try again or increase BRAIN_API_TIMEOUT.",
                status_code=504,
            )
        except httpx.RequestError as exc:
            safe_err = redact_secret(str(exc), api_key)
            raise ProviderAPIError(
                f"Could not connect to Brain API ({safe_err}). Check BRAIN_API_BASE_URL "
                "and your internet connection.",
                status_code=502,
            )

        if response.status_code >= 400:
            self._map_http_error(response, api_key)

        try:
            data = response.json()
        except ValueError:
            raise ProviderAPIError("Brain API returned invalid JSON.")

        return self._extract_content(data)

    async def stream(
        self,
        messages: list[ChatMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> AsyncIterator[str]:
        api_key, base_url, _ = self._require_config()
        url = f"{base_url}{settings.brain_chat_endpoint}"
        headers = self._build_headers(api_key)
        payload = self._build_payload(
            messages, model, temperature, max_tokens, stream=True
        )

        try:
            async with self._client() as client:
                async with client.stream(
                    "POST", url, headers=headers, json=payload
                ) as response:
                    if response.status_code >= 400:
                        await response.aread()
                        self._map_http_error(response, api_key)

                    async for line in response.aiter_lines():
                        if not line or not line.startswith("data:"):
                            continue
                        raw = line[5:].strip()
                        if raw == "[DONE]":
                            break
                        try:
                            chunk = json.loads(raw)
                        except json.JSONDecodeError:
                            continue

                        choices = chunk.get("choices")
                        if isinstance(choices, list) and choices:
                            delta = choices[0].get("delta") or {}
                            text = delta.get("content")
                            if isinstance(text, str) and text:
                                yield text
                        elif isinstance(chunk.get("delta"), str) and chunk["delta"]:
                            yield chunk["delta"]
        except httpx.TimeoutException:
            raise ProviderAPIError(
                "Streaming response from Brain API timed out.",
                status_code=504,
            )
        except httpx.RequestError as exc:
            safe_err = redact_secret(str(exc), api_key)
            raise ProviderAPIError(
                f"Connection lost while streaming from Brain API ({safe_err}).",
                status_code=502,
            )

    async def test_connection(self) -> tuple[bool, str]:
        """Verify API key and endpoint reachability without exposing credentials."""
        try:
            api_key, base_url, default_model = self._require_config()
        except ProviderConfigError as exc:
            return False, exc.message

        headers = self._build_headers(api_key)
        models_url = f"{base_url}{settings.brain_models_endpoint}"

        try:
            async with self._client() as client:
                response = await client.get(models_url, headers=headers)
                if response.status_code < 400:
                    return True, f"Connected to Brain API (default model: {default_model})."
                if response.status_code in (401, 403):
                    return False, "Authentication failed (401/403). Check BRAIN_API_KEY."
                if response.status_code == 429:
                    return False, "Connected, but rate limit reached (429)."
                return (
                    False,
                    f"Models endpoint returned HTTP {response.status_code}. Check "
                    "BRAIN_API_BASE_URL and BRAIN_MODELS_ENDPOINT.",
                )
        except httpx.TimeoutException:
            return False, "Connection test timed out."
        except httpx.RequestError as exc:
            safe_err = redact_secret(str(exc), api_key)
            return False, f"Could not reach Brain API ({safe_err})."
