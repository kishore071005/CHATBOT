# Kishore — Troubleshooting

## Backend shows "Needs .env Config" or HTTP 503
- Make sure `.env` exists in the project root (copy from `.env.example`).
- Ensure `BRAIN_API_KEY` does not start with `your_` and `BRAIN_API_BASE_URL` is not `https://api.example.com/v1`.
- Or temporarily set `CHAT_MODE=mock` in `.env` (or Settings UI) to preview the interface offline.

## Authentication Failed (401 / 403)
- Double-check `BRAIN_API_KEY` in `.env` for typos or extra quotes/spaces.
- Confirm whether your provider expects `Authorization: Bearer <key>` or a custom header like `x-api-key` (`BRAIN_AUTH_HEADER=x-api-key` and `BRAIN_AUTH_SCHEME=`).

## Rate Limit Exceeded (429)
- Wait the number of seconds shown in the error banner (`Retry-After`), or lower request frequency / switch to a higher-quota model.

## Endpoint or Model Not Found (404)
- Verify `BRAIN_API_BASE_URL`, `BRAIN_CHAT_ENDPOINT`, and `BRAIN_DEFAULT_MODEL` match your provider's documentation exactly.

## Port 8000 Already in Use
- Close any previous `uvicorn` terminal window, or run on another port:
  `backend\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8001`

## Frontend Shows Old UI Changes
- Rebuild the static bundle:
  ```powershell
  cd frontend
  npm run build
  ```
- Refresh your browser with `Ctrl+Shift+R`.

## Database Reset
- To clear all chats cleanly, use **Settings → Clear History** (two-click confirmation).
- To completely recreate the SQLite file, stop the server and delete `data/kishore.db` — it will be recreated automatically on next launch.
