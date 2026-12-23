"""Abstract provider interface so any LLM backend can plug into Kishore."""

from abc import ABC, abstractmethod
from typing import AsyncIterator
from app.models.schemas import ChatMessage


class BaseLLMProvider(ABC):
    """Contract all AI providers (Brain, OpenAI, Ollama, etc.) must implement."""

    @abstractmethod
    async def generate(
        self,
        messages: list[ChatMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        """Return a complete assistant response."""

    @abstractmethod
    def stream(
        self,
        messages: list[ChatMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> AsyncIterator[str]:
        """Yield incremental assistant text chunks."""

    @abstractmethod
    async def test_connection(self) -> tuple[bool, str]:
        """Check connectivity and credentials without leaking secrets."""
