"""Request and response schemas for Kishore API."""

from typing import Literal
from pydantic import BaseModel, Field


class ChatMessage(BaseModel):
    """Single message in a conversation turn."""

    role: Literal["system", "user", "assistant"]
    content: str = Field(..., min_length=1)


class ChatRequest(BaseModel):
    """Incoming chat completion request from the frontend."""

    messages: list[ChatMessage] = Field(..., min_length=1)
    conversation_id: str | None = None
    regenerate: bool = False
    model: str | None = None
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)
    max_tokens: int = Field(default=1024, ge=1, le=32768)
    stream: bool = True


class ChatResponse(BaseModel):
    """Non-streaming chat completion response."""

    role: Literal["assistant"] = "assistant"
    content: str
    model: str
    mode: Literal["mock", "live"] = "live"
    conversation_id: str | None = None


class ConversationCreateRequest(BaseModel):
    """Create a new local conversation."""

    title: str = Field(default="New Chat", max_length=120)


class ConversationRenameRequest(BaseModel):
    """Rename an existing conversation."""

    title: str = Field(..., min_length=1, max_length=120)


class StoredMessageResponse(BaseModel):
    """Message record returned from SQLite."""

    id: str
    conversation_id: str
    role: Literal["system", "user", "assistant"]
    content: str
    model: str | None = None
    created_at: str


class ConversationSummaryResponse(BaseModel):
    """Sidebar conversation summary."""

    id: str
    title: str
    created_at: str
    updated_at: str
    message_count: int = 0


class ConversationDetailResponse(BaseModel):
    """Conversation with full ordered message history."""

    id: str
    title: str
    created_at: str
    updated_at: str
    messages: list[StoredMessageResponse] = []


class HealthResponse(BaseModel):
    """Backend health and phase readiness status."""

    status: Literal["ok"] = "ok"
    app_name: str
    phase: str
    chat_mode: Literal["mock", "live"] = "live"
    api_configured: bool
    default_model: str


class ConnectionTestResponse(BaseModel):
    """Result of testing the configured AI provider."""

    ok: bool
    mode: Literal["mock", "live"]
    message: str


class SettingsResponse(BaseModel):
    """Safe settings snapshot returned to the frontend (never includes raw API key)."""

    model: str
    temperature: float
    max_tokens: int
    theme: Literal["dark", "light"] = "dark"
    chat_mode: Literal["mock", "live"] = "live"
    brain_api_base_url: str
    api_configured: bool
    masked_api_key: str = ""


class SettingsUpdateRequest(BaseModel):
    """Update preferences and optional local .env provider settings."""

    model: str | None = Field(default=None, max_length=120)
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    max_tokens: int | None = Field(default=None, ge=1, le=32768)
    theme: Literal["dark", "light"] | None = None
    chat_mode: Literal["mock", "live"] | None = None
    brain_api_base_url: str | None = Field(default=None, max_length=300)
    brain_api_key: str | None = Field(default=None, max_length=500)


class ClearHistoryResponse(BaseModel):
    """Result of clearing all saved conversations."""

    cleared_count: int
