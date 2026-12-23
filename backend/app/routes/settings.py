"""REST endpoints for persistent app settings and clearing history."""

from fastapi import APIRouter
from app.models.schemas import (
    ClearHistoryResponse,
    SettingsResponse,
    SettingsUpdateRequest,
)
from app.services.history_service import HistoryService
from app.services.settings_service import SettingsService

router = APIRouter(prefix="/api", tags=["settings"])
settings_service = SettingsService()
history_service = HistoryService()


@router.get("/settings", response_model=SettingsResponse)
async def get_settings() -> SettingsResponse:
    """Return persistent settings and masked API key status."""
    return SettingsResponse(**settings_service.get_settings())


@router.put("/settings", response_model=SettingsResponse)
async def update_settings(payload: SettingsUpdateRequest) -> SettingsResponse:
    """Save settings to SQLite and optionally update local .env safely."""
    updated = settings_service.update_settings(
        model=payload.model,
        temperature=payload.temperature,
        max_tokens=payload.max_tokens,
        theme=payload.theme,
        chat_mode=payload.chat_mode,
        brain_api_base_url=payload.brain_api_base_url,
        brain_api_key=payload.brain_api_key,
    )
    return SettingsResponse(**updated)


@router.delete("/conversations", response_model=ClearHistoryResponse)
async def clear_conversations() -> ClearHistoryResponse:
    """Clear all local conversations and messages from SQLite."""
    count = history_service.clear_all_conversations()
    return ClearHistoryResponse(cleared_count=count)
