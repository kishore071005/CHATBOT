# Kishore — System Architecture

## Overview
Kishore uses a local client-server architecture designed for security, simplicity, and future AI extensibility. The React frontend **never** calls your external AI provider directly and **never** receives your raw API key.

```text
Browser (http://127.0.0.1:8000)
  └── React + Vite UI (Sidebar, ChatArea, MessageBubble, SettingsModal)
        │  HTTP / SSE (localhost only — no API keys)
        ▼
Local FastAPI Backend (backend/app/main.py)
  ├── Routes: /api/health, /api/chat, /api/conversations, /api/settings, /api/connection/test
  ├── Services:
  │     ├── ChatService (provider selection, future RAG/tool hooks)
  │     ├── HistoryService (SQLite CRUD, title & content search)
  │     └── SettingsService (SQLite preferences + safe .env upsert)
  ├── Provider Layer (modular adapter pattern):
  │     ├── BaseLLMProvider (abstract contract)
  │     ├── BrainProvider (configurable HTTP/SSE adapter)
  │     └── MockProvider (offline UI preview mode)
  └── Local Storage:
        ├── data/kishore.db (SQLite: conversations, messages, app_settings)
        └── .env (local secrets — gitignored)
```

## Key Security Boundaries
1. **Backend-Only Credentials**: `BRAIN_API_KEY` is read on demand from environment variables in `backend/app/config.py`.
2. **Masked Preview Only**: `GET /api/settings` returns only `api_configured` and `masked_api_key` (e.g., `sk-t••••9876`).
3. **Secret Redaction**: `backend/app/providers/errors.py` runs `redact_secret()` on upstream error messages before returning them to the UI.
4. **Local Database**: Conversations are stored in `data/kishore.db` with `PRAGMA foreign_keys = ON` and `WAL` mode.

## Project Structure
```text
CHATBOT TEST/
├── backend/
│   ├── app/
│   │   ├── main.py                 # FastAPI app, lifespan DB init, static UI mount
│   │   ├── config.py               # Safe .env loader & runtime settings
│   │   ├── database.py             # SQLite schema & connection helper
│   │   ├── models/schemas.py       # Pydantic request/response models
│   │   ├── providers/
│   │   │   ├── base.py             # Abstract BaseLLMProvider
│   │   │   ├── brain_provider.py   # Brain HTTP/SSE adapter
│   │   │   ├── mock_provider.py    # Offline mock provider
│   │   │   └── errors.py           # Typed errors + secret redaction
│   │   ├── services/
│   │   │   ├── chat_service.py     # Chat orchestration
│   │   │   ├── history_service.py  # SQLite conversation history
│   │   │   └── settings_service.py # SQLite preferences + .env upsert
│   │   └── routes/
│   │       ├── chat.py             # /api/chat & /api/connection/test
│   │       ├── conversations.py    # /api/conversations CRUD & search
│   │       └── settings.py         # /api/settings & DELETE /api/conversations
│   ├── tests/                      # Automated pytest suite (23 tests)
│   ├── pyproject.toml
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/chatClient.js       # Local backend fetch & SSE client
│   │   ├── components/             # Sidebar, ChatArea, MessageBubble, ChatInput, SettingsModal
│   │   ├── App.jsx
│   │   ├── main.jsx
│   │   └── styles.css
│   ├── package.json
│   └── vite.config.js
├── .env.example
├── .gitignore
├── start.bat
└── *.md documentation
```
