@echo off
echo =============================================
echo ReviewGuard-AI AI - Quick Start
echo =============================================

echo.
echo [1/2] Starting Backend (FastAPI)...
start "ReviewGuard-AI Backend" cmd /k "cd /d %~dp0 && uvicorn backend.main:app --reload --port 8000"

echo.
echo [2/2] Starting Frontend (Vite + React)...
start "ReviewGuard-AI Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo Both servers are starting...
echo Backend: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo Frontend: http://localhost:5173
echo.
pause
