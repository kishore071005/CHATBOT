@echo off
setlocal
title Kishore - Personal AI Assistant

set "ROOT_DIR=%~dp0"
cd /d "%ROOT_DIR%"

if not exist "%ROOT_DIR%.env" (
    echo [INFO] .env not found. Creating from .env.example...
    copy "%ROOT_DIR%.env.example" "%ROOT_DIR%.env" >nul
    echo [ACTION] Please open .env and set BRAIN_API_KEY, BRAIN_API_BASE_URL, and BRAIN_DEFAULT_MODEL
    echo          ^(or configure them in Kishore Settings after launch^).
    echo.
)

if not exist "%ROOT_DIR%backend\.venv\Scripts\python.exe" (
    echo [ERROR] Python virtual environment not found at backend\.venv
    echo         Run setup commands from SETUP_GUIDE.md first.
    pause
    exit /b 1
)

if not exist "%ROOT_DIR%frontend\dist\index.html" (
    echo [INFO] Built frontend not found. Running npm run build...
    pushd "%ROOT_DIR%frontend"
    call npm run build
    if errorlevel 1 (
        echo [ERROR] Frontend build failed.
        popd
        pause
        exit /b 1
    )
    popd
)

echo [INFO] Starting Kishore at http://127.0.0.1:8000 ...
start "" cmd /c "timeout /t 2 /nobreak >nul && start http://127.0.0.1:8000"

cd /d "%ROOT_DIR%backend"
"%ROOT_DIR%backend\.venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000
pause
