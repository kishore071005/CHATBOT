"""REST endpoints for persistent local conversation history (SQLite)."""

from fastapi import APIRouter, HTTPException, Query
from app.models.schemas import (
    ConversationCreateRequest,
    ConversationDetailResponse,
    ConversationRenameRequest,
    ConversationSummaryResponse,
)
from app.services.history_service import HistoryService

router = APIRouter(prefix="/api/conversations", tags=["conversations"])
history_service = HistoryService()


@router.get("", response_model=list[ConversationSummaryResponse])
async def list_conversations(q: str | None = Query(default=None, max_length=200)):
    """List conversations ordered by most recent update, with optional search."""
    return history_service.list_conversations(search=q)


@router.post("", response_model=ConversationSummaryResponse, status_code=201)
async def create_conversation(payload: ConversationCreateRequest):
    """Create a new persistent conversation."""
    return history_service.create_conversation(title=payload.title)


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation(conversation_id: str):
    """Fetch a conversation and all saved messages with timestamps."""
    conv = history_service.get_conversation(conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conv


@router.patch("/{conversation_id}", response_model=ConversationSummaryResponse)
async def rename_conversation(
    conversation_id: str, payload: ConversationRenameRequest
):
    """Rename a saved conversation."""
    updated = history_service.rename_conversation(conversation_id, payload.title)
    if updated is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return updated


@router.delete("/{conversation_id}")
async def delete_conversation(conversation_id: str):
    """Delete a conversation and all of its messages."""
    deleted = history_service.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return {"deleted": True, "id": conversation_id}
