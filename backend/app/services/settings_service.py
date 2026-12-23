"""Persistent settings service (SQLite preferences + safe backend-only .env updates)."""

from datetime import datetime, timezone
from pathlib import Path
import os
from app.config import ENV_PATH, settings
from app.database import get_connection


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _upsert_env_values(env_path: Path, updates: dict[str, str]) -> None:
    """Safely update or append KEY=VALUE entries in a local .env file."""
    env_path.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    if env_path.exists():
        lines = env_path.read_text(encoding="utf-8").splitlines()

    remaining = dict(updates)
    new_lines: list[str] = []

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in line:
            new_lines.append(line)
            continue
        key = line.split("=", 1)[0].strip()
        if key in remaining:
            new_lines.append(f"{key}={remaining.pop(key)}")
        else:
            new_lines.append(line)

    for key, value in remaining.items():
        new_lines.append(f"{key}={value}")

    env_path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


class SettingsService:
    """Stores UI preferences in SQLite and updates .env secrets securely."""

    def __init__(self, db_path: Path | None = None, env_path: Path | None = None) -> None:
        self._db_path = db_path
        self._env_path = env_path

    def _read_db_settings(self) -> dict[str, str]:
        with get_connection(self._db_path) as conn:
            rows = conn.execute("SELECT key, value FROM app_settings").fetchall()
        return {row["key"]: row["value"] for row in rows}

    def _write_db_settings(self, values: dict[str, str]) -> None:
        now = _utc_now()
        with get_connection(self._db_path) as conn:
            for key, value in values.items():
                conn.execute(
                    """
                    INSERT INTO app_settings (key, value, updated_at)
                    VALUES (?, ?, ?)
                    ON CONFLICT(key) DO UPDATE SET
                        value = excluded.value,
                        updated_at = excluded.updated_at
                    """,
                    (key, value, now),
                )

    def get_settings(self) -> dict:
        stored = self._read_db_settings()
        try:
            temperature = float(stored.get("temperature", "0.7"))
        except ValueError:
            temperature = 0.7

        try:
            max_tokens = int(stored.get("max_tokens", "1024"))
        except ValueError:
            max_tokens = 1024

        return {
            "model": stored.get("model", settings.brain_default_model),
            "temperature": temperature,
            "max_tokens": max_tokens,
            "theme": stored.get("theme", "dark") if stored.get("theme") in ("dark", "light") else "dark",
            "chat_mode": settings.chat_mode,
            "brain_api_base_url": settings.brain_api_base_url,
            "api_configured": settings.is_brain_configured,
            "masked_api_key": settings.masked_api_key,
        }

    def update_settings(
        self,
        *,
        model: str | None = None,
        temperature: float | None = None,
        max_tokens: int | None = None,
        theme: str | None = None,
        chat_mode: str | None = None,
        brain_api_base_url: str | None = None,
        brain_api_key: str | None = None,
    ) -> dict:
        db_updates: dict[str, str] = {}
        env_updates: dict[str, str] = {}

        if model is not None and model.strip():
            clean_model = model.strip()
            db_updates["model"] = clean_model
            env_updates["BRAIN_DEFAULT_MODEL"] = clean_model
        if temperature is not None:
            db_updates["temperature"] = str(temperature)
        if max_tokens is not None:
            db_updates["max_tokens"] = str(max_tokens)
        if theme in ("dark", "light"):
            db_updates["theme"] = theme

        if chat_mode in ("live", "mock"):
            env_updates["CHAT_MODE"] = chat_mode
        if brain_api_base_url is not None and brain_api_base_url.strip():
            env_updates["BRAIN_API_BASE_URL"] = brain_api_base_url.strip().rstrip("/")
        if brain_api_key is not None and brain_api_key.strip():
            # Never log or return raw API key
            env_updates["BRAIN_API_KEY"] = brain_api_key.strip()

        if db_updates:
            self._write_db_settings(db_updates)

        if env_updates:
            target_env = self._env_path or ENV_PATH
            # On Vercel serverless the project directory is read-only; keep env vars in memory
            # and configure persistent secrets via Vercel Project Settings -> Environment Variables.
            if not os.getenv("VERCEL"):
                try:
                    _upsert_env_values(target_env, env_updates)
                except OSError:
                    pass
            for key, value in env_updates.items():
                os.environ[key] = value

        return self.get_settings()
