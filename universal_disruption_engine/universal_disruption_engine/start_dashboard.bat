@echo off
REM Start Interactive Air Pollutant Forecast Dashboard
REM This script starts both the FastAPI backend and the interactive dashboard

echo.
echo ===============================================
echo  Air Pollutant Forecast Dashboard - Startup
echo ===============================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    pause
    exit /b 1
)

REM Install dependencies if needed
echo [1/3] Checking dependencies...
pip install -r requirements.txt >nul 2>&1

echo [2/3] Starting FastAPI backend...
start "FastAPI Backend" cmd /k "python -m uvicorn backend.api:app --reload --host 0.0.0.0 --port 8000"

echo [3/3] Starting Dashboard Server...
timeout /t 3 /nobreak
start "Dashboard Server" cmd /k "python serve_dashboard.py"

echo.
echo ===============================================
echo  ✅ Services are starting...
echo ===============================================
echo.
echo Backend:  http://localhost:8000
echo Dashboard: http://localhost:3000
echo API Docs: http://localhost:8000/docs
echo.
echo Press Ctrl+C in any window to stop that service
echo.
pause
