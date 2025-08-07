@echo off
REM Windows Batch Script to Start FastAPI Backend
REM AI Multi-Model Web Application Backend Starter (without dependencies installation)

echo ============================================
echo   FastAPI Backend Startup Script
echo   AI Multi-Model Web Application v2.0.0
echo ============================================
echo.

REM Change to backend directory
echo [INFO] Changing to backend directory...
cd /d "%~dp0backend"

REM Check if we're in the correct directory
if not exist "main.py" (
    echo [ERROR] main.py not found in backend directory!
    echo [ERROR] Expected location: backend\main.py
    echo [ERROR] Please check the project structure.
    pause
    exit /b 1
)

echo [INFO] Found main.py
echo.

REM Check if Python is available
py --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH!
    echo [ERROR] Please install Python 3.8+ and ensure it's in your PATH.
    pause
    exit /b 1
)

echo [INFO] Python version check:
py --version
echo.

REM Check if uvicorn is available
py -c "import uvicorn" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] uvicorn not properly installed!
    echo [ERROR] Please install uvicorn manually: pip install uvicorn[standard]
    pause
    exit /b 1
)

echo [INFO] Starting FastAPI server with uvicorn...
echo [INFO] Server will start on: http://localhost:8000
echo [INFO] API Documentation: http://localhost:8000/docs
echo [INFO] Health Check: http://localhost:8000/health
echo.
echo [INFO] Press Ctrl+C to stop the server
echo ============================================
echo.

REM Start the FastAPI server
py -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload --log-level info

REM Check if the server started successfully
if errorlevel 1 (
    echo.
    echo [ERROR] Failed to start FastAPI server!
    echo [ERROR] Common issues:
    echo [ERROR] - Port 8000 might be in use
    echo [ERROR] - Missing dependencies
    echo [ERROR] - Configuration errors
    echo.
    echo [INFO] Try running: py main.py
    echo [INFO] Or check the error messages above
) else (
    echo.
    echo [INFO] FastAPI server has stopped.
)

echo.
echo ============================================
echo Press any key to exit...
pause >nul
