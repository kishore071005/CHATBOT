"""Chat endpoints using ChatService and automatic SQLite history persistence."""

import json
from typing import AsyncIterator
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import StreamingResponse
from app.config import settings
from app.models.schemas import ChatRequest, ChatResponse, ConnectionTestResponse
from app.providers.errors import ProviderError
from app.services.chat_service import ChatService
from app.services.history_service import HistoryService

router = APIRouter(prefix="/api", tags=["chat"])
chat_service = ChatService()
history_service = HistoryService()


def _prepare_persistence(payload: ChatRequest) -> str | None:
    """Persist user prompt (or remove previous reply on regenerate) if linked."""
    conv_id = payload.conversation_id
    if not conv_id:
        return None

    existing = history_service.get_conversation(conv_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")

    if payload.regenerate:
        history_service.delete_last_assistant_message(conv_id)
    else:
        last_user = next(
            (m.content for m in reversed(payload.messages) if m.role == "user"),
            None,
        )
        if last_user:
            history_service.add_message(conv_id, role="user", content=last_user)
            history_service.auto_title_if_default(conv_id, last_user)

    return conv_id


async def _sse_stream(
    request: Request,
    payload: ChatRequest,
    model_name: str,
    conv_id: str | None,
) -> AsyncIterator[str]:
    """Stream provider text deltas over SSE and save completed text to SQLite."""
    collected: list[str] = []
    try:
        async for delta in chat_service.stream(
            messages=payload.messages,
            model=model_name,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens,
        ):
            if await request.is_disconnected():
                break
            collected.append(delta)
            yield f"data: {json.dumps({'delta': delta, 'model': model_name})}\n\n"
    except ProviderError as exc:
        yield f"data: {json.dumps({'error': exc.message})}\n\n"
        return
    except Exception:
        yield f"data: {json.dumps({'error': 'Unexpected server error while generating response.'})}\n\n"
        return

    full_text = "".join(collected)
    if conv_id and full_text.strip():
        history_service.add_message(
            conv_id, role="assistant", content=full_text, model=model_name
        )

    yield f"data: {json.dumps({'done': True, 'model': model_name, 'conversation_id': conv_id})}\n\n"


@router.post("/chat")
async def chat_endpoint(payload: ChatRequest, request: Request):
    """Handle chat completions via the active provider (live Brain or mock)."""
    model_name = (payload.model or "").strip() or settings.brain_default_model
    conv_id = _prepare_persistence(payload)

    if payload.stream:
        return StreamingResponse(
            _sse_stream(request, payload, model_name, conv_id),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )

    try:
        content = await chat_service.generate(
            messages=payload.messages,
            model=model_name,
            temperature=payload.temperature,
            max_tokens=payload.max_tokens,
        )
    except ProviderError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message)

    if conv_id:
        history_service.add_message(
            conv_id, role="assistant", content=content, model=model_name
        )

    return ChatResponse(
        content=content,
        model=model_name,
        mode=chat_service.active_mode,
        conversation_id=conv_id,
    )


@router.post("/connection/test", response_model=ConnectionTestResponse)
async def test_connection_endpoint() -> ConnectionTestResponse:
    """Safely test API connectivity without exposing secrets."""
    ok, message = await chat_service.test_connection()
    return ConnectionTestResponse(
        ok=ok,
        mode=chat_service.active_mode,
        message=message,
    )
