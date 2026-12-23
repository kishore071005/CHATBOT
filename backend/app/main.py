"""FastAPI application entry point for Kishore."""

from contextlib import asynccontextmanager
import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import init_db
from app.models.schemas import HealthResponse
from app.routes.chat import router as chat_router
from app.routes.conversations import router as conversations_router
from app.routes.settings import router as settings_router


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize local SQLite database cleanly on startup."""
    try:
        init_db()
    except Exception:
        # Keep app responsive even if ephemeral storage cannot initialize on cold start
        pass
    yield


app = FastAPI(
    title=f"{settings.app_name} API",
    version="0.5.0",
    description="Local backend for Kishore personal AI assistant",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router)
app.include_router(conversations_router)
app.include_router(settings_router)


@app.get("/api/health", response_model=HealthResponse, tags=["system"])
async def health_check() -> HealthResponse:
    """Return local server health status without exposing secrets."""
    return HealthResponse(
        app_name=settings.app_name,
        phase="Phase 5 - Settings & Error Handling",
        chat_mode=settings.chat_mode,
        api_configured=settings.is_brain_configured,
        default_model=settings.brain_default_model,
    )


# Serve built React frontend in single-server local mode (Vercel serves frontend/dist directly)
FRONTEND_DIST = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if not os.getenv("VERCEL") and FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="frontend")
