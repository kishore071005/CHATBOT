"""FastAPI application entry point for Kishore."""

from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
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


# Serve built React frontend in both local single-server mode and Vercel FastAPI routing
ROOT_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
ASSETS_DIR = FRONTEND_DIST / "assets"

if ASSETS_DIR.exists():
    app.mount("/assets", StaticFiles(directory=str(ASSETS_DIR)), name="assets")


@app.get("/", include_in_schema=False)
async def serve_root():
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return {"status": "ok", "app_name": settings.app_name, "message": "API is running"}


@app.get("/{full_path:path}", include_in_schema=False)
async def serve_spa(full_path: str):
    if full_path.startswith("api/"):
        raise HTTPException(status_code=404, detail="Not Found")
    candidate = FRONTEND_DIST / full_path
    if candidate.is_file():
        return FileResponse(str(candidate))
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    raise HTTPException(status_code=404, detail="Not Found")
