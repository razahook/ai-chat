@echo off
REM Windows Batch Script to Start React Frontend
REM AI Multi-Model Web Application Frontend Starter

echo ============================================
echo   React Frontend Startup Script
echo   AI Multi-Model Web Application v2.0.0
echo ============================================
echo.

REM Change to frontend directory
echo [INFO] Changing to frontend directory...
cd /d "%~dp0frontend"

REM Check if we're in the correct directory
if not exist "package.json" (
    echo [ERROR] package.json not found in frontend directory!
    echo [ERROR] Expected location: frontend\package.json
    echo [ERROR] Please check the project structure.
    pause
    exit /b 1
)

echo [INFO] Found package.json
echo.

REM Check if Node.js is available
node --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js is not installed or not in PATH!
    echo [ERROR] Please install Node.js from https://nodejs.org/
    pause
    exit /b 1
)

echo [INFO] Node.js version check:
node --version
echo.

REM Check if npm is available
npm --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] npm not available!
    echo [ERROR] Please reinstall Node.js with npm included.
    pause
    exit /b 1
)

echo [INFO] npm version check:
npm --version
echo.

echo [INFO] Starting React development server...
echo [INFO] Frontend will start on: http://localhost:3000
echo [INFO] The browser should open automatically
echo.
echo [INFO] Press Ctrl+C to stop the development server
echo ============================================
echo.

REM Start the React development server
npm start

REM Check if the server started successfully
if errorlevel 1 (
    echo.
    echo [ERROR] Failed to start React development server!
    echo [ERROR] Common issues:
    echo [ERROR] - Port 3000 might be in use
    echo [ERROR] - Missing dependencies (try: npm install)
    echo [ERROR] - Node.js version incompatibility
    echo.
    echo [INFO] Try running: npm install
    echo [INFO] Or check the error messages above
) else (
    echo.
    echo [INFO] React development server has stopped.
)

echo.
echo ============================================
echo Press any key to exit...
pause >nul