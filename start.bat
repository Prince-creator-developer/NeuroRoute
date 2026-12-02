@echo off
echo.
echo ============================================
echo   NeuroRoute - Backend + Frontend Launcher
echo ============================================
echo.

:: Check for .env
if not exist "backend\.env" (
    echo [!] backend\.env not found. Copying from .env.example...
    copy "backend\.env.example" "backend\.env"
    echo [!] Please open backend\.env and fill in your API keys, then re-run this script.
    pause
    exit /b 1
)

:: Start backend in a new window
echo [1] Starting FastAPI backend on http://localhost:8000 ...
start "NeuroRoute Backend" cmd /k "cd backend && .venv\Scripts\activate && uvicorn main:app --reload --port 8000"

:: Wait a moment then start frontend
timeout /t 3 /nobreak >nul

echo [2] Starting React frontend on http://localhost:5173 ...
start "NeuroRoute Frontend" cmd /k "cd frontend && npm run dev"

echo.
echo Both servers starting in separate windows.
echo Backend: http://localhost:8000/docs
echo Frontend: http://localhost:5173
echo.
pause
