"""Offline mock provider for UI preview and automated tests."""

import asyncio
from typing import AsyncIterator
from app.config import settings
from app.models.schemas import ChatMessage
from app.providers.base import BaseLLMProvider


class MockProvider(BaseLLMProvider):
    """Returns realistic Markdown + code replies without calling an external API."""

    def _build_reply(self, messages: list[ChatMessage]) -> str:
        last_user = next(
            (m.content for m in reversed(messages) if m.role == "user"),
            messages[-1].content,
        )
        turns = sum(1 for m in messages if m.role == "user")
        return (
            f"Hello! I am **{settings.app_name}** (Mock Preview Mode).\n\n"
            f"You asked (turn {turns}):\n> {last_user.strip()}\n\n"
            "To switch to live AI replies, copy `.env.example` to `.env`, add your "
            "**Brain** API base URL, model, and key, and set `CHAT_MODE=live`.\n\n"
            "```python\n"
            "def greet(name: str = 'Kishore') -> str:\n"
            "    return f'Hello from {name}!'\n"
            "\n"
            "print(greet())\n"
            "```"
        )

    async def generate(
        self,
        messages: list[ChatMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> str:
        return self._build_reply(messages)

    async def stream(
        self,
        messages: list[ChatMessage],
        model: str | None = None,
        temperature: float = 0.7,
        max_tokens: int = 1024,
    ) -> AsyncIterator[str]:
        reply = self._build_reply(messages)
        words = reply.split(" ")
        for idx, word in enumerate(words):
            yield word if idx == 0 else f" {word}"
            await asyncio.sleep(0.025)

    async def test_connection(self) -> tuple[bool, str]:
        return True, "Mock provider is active (offline preview mode)."
