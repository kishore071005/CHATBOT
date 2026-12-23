# Kishore — Setup Guide (Windows)

## Prerequisites
- **Windows 10/11**
- **Python 3.11+** (verified with Python 3.13.7)
- **Node.js 18+** & **npm** (verified with Node v20.18.1 / npm 10.8.2)

## One-Time Installation
Open PowerShell in the project folder (`CHATBOT TEST`):

### 1. Backend Setup
```powershell
python -m venv backend\.venv
backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
```

### 2. Frontend Setup & Build
```powershell
cd frontend
npm install
npm run build
cd ..
```

### 3. Environment Configuration
```powershell
Copy-Item .env.example .env
```
Open `.env` and fill in your real `BRAIN_API_KEY`, `BRAIN_API_BASE_URL`, and `BRAIN_DEFAULT_MODEL`. (See [API_CONFIGURATION.md](API_CONFIGURATION.md).)

## Running Kishore (Everyday Use)
Double-click **`start.bat`** or run:
```powershell
.\start.bat
```
Open `http://127.0.0.1:8000` in your browser.

## Running in Development Mode (Hot Reload)
Terminal 1 (Backend):
```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```
Terminal 2 (Frontend):
```powershell
cd frontend
npm run dev
```
Open `http://localhost:5173` (Vite proxies `/api` requests to port `8000`).

## Running Tests
```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```
