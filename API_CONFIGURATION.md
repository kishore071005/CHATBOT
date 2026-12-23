# Kishore — API Configuration Guide

All provider settings live in your local `.env` file (copied from `.env.example`). Never commit `.env` to Git.

## Required Variables (Live Mode)
| Variable | Description | Example |
| :--- | :--- | :--- |
| `CHAT_MODE` | `live` for Brain API, `mock` for offline UI preview | `live` |
| `BRAIN_API_KEY` | Your secret API key (never exposed to frontend) | `sk-...` |
| `BRAIN_API_BASE_URL` | Provider base URL without trailing slash | `https://api.provider.com/v1` |
| `BRAIN_DEFAULT_MODEL` | Default model identifier from provider docs | `model-name` |

## Optional Customization Variables
If your Brain provider uses a custom path or authentication header:
| Variable | Default | Description |
| :--- | :--- | :--- |
| `BRAIN_CHAT_ENDPOINT` | `/chat/completions` | Path appended to `BRAIN_API_BASE_URL` |
| `BRAIN_MODELS_ENDPOINT` | `/models` | Used by **Test Connection** |
| `BRAIN_AUTH_HEADER` | `Authorization` | Header name (e.g., `x-api-key`) |
| `BRAIN_AUTH_SCHEME` | `Bearer` | Prefix before key (leave empty for raw `x-api-key`) |
| `BRAIN_API_TIMEOUT` | `60` | Request timeout in seconds |

## Updating Settings from the UI
You can also open **Settings** in Kishore to:
- Switch between **Live Brain API** and **Mock Preview**
- Paste a new API key (saved strictly to local `.env`, displayed masked only)
- Update Base URL, Model, Temperature, Max Tokens, and Theme
- Click **Test Connection** to verify reachability and auth

## Adding a Non-OpenAI-Compatible Provider Later
Create a new class inheriting from `BaseLLMProvider` in `backend/app/providers/` implementing `generate()`, `stream()`, and `test_connection()`, then return it from `ChatService.get_provider()`.
