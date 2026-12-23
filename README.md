# Kishore — Personal AI Assistant

**Kishore** is a private, local-first AI chatbot inspired by ChatGPT. It runs entirely on your Windows laptop using Python (FastAPI), SQLite, and React (Vite), keeping your API key strictly on the backend and storing all conversation history locally.

## Features
- **ChatGPT-style Interface**: Collapsible sidebar, clean welcome screen, Markdown rendering, syntax-formatted code blocks with copy buttons, message copy, regenerate, and stop generation.
- **Streaming & Error Handling**: Server-Sent Events (SSE) real-time streaming with clean handling for auth errors (`401/403`), rate limits (`429`), timeouts, and upstream failures.
- **Persistent Local History**: Built-in SQLite database (`data/kishore.db`) with auto-save, timestamps, auto-titling, rename, delete, and search across both titles and message contents.
- **Secure Settings UI**: Configure model, temperature, max tokens, theme (Dark/Light), chat mode (`live` / `mock`), and save your Brain API key directly to your local `.env` (returned masked only, never exposed in full).
- **Test Connection & Clear History**: Built-in provider connectivity check and two-click confirmation for clearing history.
- **Future-Ready Architecture**: Modular `BaseLLMProvider` adapter, service layer (`ChatService`), and `metadata_json` column in SQLite ready for RAG, documents, vision, voice, and tool calling.

## Quick Start (Windows)
1. Copy `.env.example` to `.env` and fill in your Brain API details (`BRAIN_API_KEY`, `BRAIN_API_BASE_URL`, `BRAIN_DEFAULT_MODEL`).
2. Double-click **`start.bat`** (or run `.\start.bat` in PowerShell).
3. Your browser opens **Kishore** at `http://127.0.0.1:8000`.

## Documentation
- [ARCHITECTURE.md](ARCHITECTURE.md) — System design, data flow, and folder structure
- [SETUP_GUIDE.md](SETUP_GUIDE.md) — Fresh installation & dev mode commands
- [API_CONFIGURATION.md](API_CONFIGURATION.md) — Brain API `.env` setup and custom header options
- [TROUBLESHOOTING.md](TROUBLESHOOTING.md) — Common errors and fixes
- [FUTURE_ENHANCEMENTS.md](FUTURE_ENHANCEMENTS.md) — Roadmap for RAG, PDFs, voice, and agents

## Security Notes
- Never commit `.env` or share your real API key in chat/GitHub.
- `.gitignore` excludes `.env`, `.venv/`, `node_modules/`, `frontend/dist/`, and `data/`.
- API requests containing credentials are sent exclusively by the local FastAPI backend.
