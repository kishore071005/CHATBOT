"""Application configuration loaded safely from environment variables."""

from pathlib import Path
import os
from dotenv import load_dotenv

# Resolve project root (CHATBOT TEST/)
ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_PATH = ROOT_DIR / ".env"

# Load .env if present; never log secret values
load_dotenv(dotenv_path=ENV_PATH)


def _is_placeholder(value: str) -> bool:
    cleaned = value.strip()
    return (
        not cleaned
        or cleaned.startswith("your_")
        or "api.example.com" in cleaned.lower()
    )


class Settings:
    """Centralized runtime settings for Kishore."""

    def __init__(self) -> None:
        self.app_name: str = os.getenv("APP_NAME", "Kishore")
        self.app_host: str = os.getenv("APP_HOST", "127.0.0.1")
        self.app_port: int = int(os.getenv("APP_PORT", "8000"))

        raw_origins = os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000",
        )
        self.cors_origins: list[str] = [
            origin.strip() for origin in raw_origins.split(",") if origin.strip()
        ]

        default_db = (
            "/tmp/kishore.db"
            if os.getenv("VERCEL")
            else str(ROOT_DIR / "data/kishore.db")
        )
        raw_db = os.getenv("DATABASE_PATH")
        self.database_path: Path = (
            Path(raw_db) if raw_db and Path(raw_db).is_absolute()
            else (ROOT_DIR / raw_db if raw_db else Path(default_db))
        )

    @property
    def chat_mode(self) -> str:
        raw = os.getenv("CHAT_MODE", "live").strip().lower()
        return raw if raw in ("live", "mock") else "live"

    @property
    def brain_api_key(self) -> str:
        """Read API key dynamically from environment without logging it."""
        return os.getenv("BRAIN_API_KEY", "").strip()

    @property
    def brain_api_base_url(self) -> str:
        return os.getenv("BRAIN_API_BASE_URL", "https://api.example.com/v1").strip().rstrip("/")

    @property
    def brain_chat_endpoint(self) -> str:
        ep = os.getenv("BRAIN_CHAT_ENDPOINT", "/chat/completions").strip()
        return ep if ep.startswith("/") else f"/{ep}"

    @property
    def brain_models_endpoint(self) -> str:
        ep = os.getenv("BRAIN_MODELS_ENDPOINT", "/models").strip()
        return ep if ep.startswith("/") else f"/{ep}"

    @property
    def brain_default_model(self) -> str:
        return os.getenv("BRAIN_DEFAULT_MODEL", "default-model").strip()

    @property
    def brain_auth_header(self) -> str:
        return os.getenv("BRAIN_AUTH_HEADER", "Authorization").strip()

    @property
    def brain_auth_scheme(self) -> str:
        return os.getenv("BRAIN_AUTH_SCHEME", "Bearer").strip()

    @property
    def brain_api_timeout(self) -> float:
        try:
            return float(os.getenv("BRAIN_API_TIMEOUT", "60"))
        except ValueError:
            return 60.0

    @property
    def has_api_key(self) -> bool:
        return not _is_placeholder(self.brain_api_key)

    @property
    def has_base_url(self) -> bool:
        return not _is_placeholder(self.brain_api_base_url)

    @property
    def is_brain_configured(self) -> bool:
        return self.has_api_key and self.has_base_url

    @property
    def masked_api_key(self) -> str:
        """Return a safe masked preview (never expose the full key)."""
        key = self.brain_api_key
        if _is_placeholder(key):
            return ""
        if len(key) <= 8:
            return "••••"
        return f"{key[:4]}••••{key[-4:]}"


settings = Settings()
