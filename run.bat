@echo off
echo ============================================================
echo   AI Text Summarizer - Starting Application
echo ============================================================
echo.

REM Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH.
    echo Please install Python 3.10+ from https://python.org
    pause
    exit /b 1
)

REM Install dependencies if needed
echo Checking / installing dependencies...
pip install -r requirements.txt --quiet

REM Change to backend directory and run
echo.
echo Starting Flask server at http://127.0.0.1:5000
echo Press CTRL+C to stop the server.
echo.
cd backend
python app.py

pause
