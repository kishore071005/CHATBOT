"""Chat orchestration service sitting between FastAPI routes and LLM providers.

Keeping this layer separate makes it easy to plug in Phase 4 SQLite persistence
and future RAG / document / tool-calling pipelines without rewriting routes.
"""

from typing import AsyncIterator
from app.config import settings
from app.models.schemas import ChatMessage
from app.providers.base import BaseLLMProvider
from app.providers.brain_provider import BrainProvider
from app.providers.mock_provider import MockProvider


class ChatService:
    """Routes chat requests to the active LLM provider."""

    def __init__(self, provider: BaseLLMProvider | None = None) -> None:
        self._explicit_provider = provider

    @property
    def active_mode(self) -> str:
        if self._explicit_provider is not None:
            return "mock" if isinstance(self._explicit_provider, MockProvider) else "live"
        return settings.chat_mode

    def get_provider(self) -> BaseLLMProvider:
        if self._explicit_provider is not None:
            return self._explicit_provider
        if settings.chat_mode == "mock":
            return MockProvider()
        return BrainProvider()

    async def generate(
        self,
        messages: list[ChatMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        provider = self.get_provider()
        return await provider.generate(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def stream(
        self,
        messages: list[ChatMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> AsyncIterator[str]:
        provider = self.get_provider()
        return provider.stream(
            messages=messages,
            model=model,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    async def test_connection(self) -> tuple[bool, str]:
        return await self.get_provider().test_connection()
