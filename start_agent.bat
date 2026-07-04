@echo off
REM ============================================================
REM Personal Agent Launcher
REM Double-click this file to start everything: Qdrant, venv, server
REM ============================================================

REM --- EDIT THIS LINE: path to your project folder ---
set PROJECT_DIR=D:\Work\Programming\My Web Sites\Local Agent\local-agent

echo.
echo === Personal Agent Launcher ===
echo Project: %PROJECT_DIR%
echo.

cd /d "%PROJECT_DIR%"
if errorlevel 1 (
    echo [ERROR] Could not find project folder: %PROJECT_DIR%
    echo Edit PROJECT_DIR at the top of this script.
    pause
    exit /b 1
)

echo [1/3] Starting Qdrant via Docker...
docker compose up -d
if errorlevel 1 (
    echo [ERROR] Docker compose failed. Is Docker Desktop running?
    pause
    exit /b 1
)

REM give Qdrant a couple seconds to come up
timeout /t 3 /nobreak >nul

echo [2/3] Activating virtual environment...
call venv\Scripts\activate.bat
if errorlevel 1 (
    echo [ERROR] Could not activate venv. Does venv\Scripts\activate.bat exist?
    pause
    exit /b 1
)

echo [3/3] Starting server on http://0.0.0.0:8000 ...
echo (Leave this window open. Close it or press Ctrl+C to stop the agent.)
echo.

REM Open the voice UI in your default browser a few seconds after
REM launch (gives uvicorn time to finish starting up first).
start "" /min cmd /c "timeout /t 4 /nobreak >nul & start http://localhost:8000/ui/"

uvicorn server:app --host 0.0.0.0 --port 8000

REM If uvicorn exits/crashes, keep window open so you can read the error
echo.
echo === Server stopped ===
pause
