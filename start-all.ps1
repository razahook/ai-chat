# PowerShell Master Startup Script for Agentic Development Environment
# Coordinates FastAPI Backend, React Frontend, and Browser WebUI
# Enhanced AI Multi-Model Web Application - Complete Stack Launcher

Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  AGENTIC DEVELOPMENT ENVIRONMENT - MASTER STARTUP" -ForegroundColor Cyan
Write-Host "  AI Multi-Model Web Application v2.0.0" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "This script will start the main components of the application:" -ForegroundColor White
Write-Host "  1. Serena MCP Server (Port 24283) - AI Assistant with MCP Tools" -ForegroundColor White
Write-Host "  2. FastAPI Backend Server (Port 8000) - with Autonomous Browser Automation" -ForegroundColor White
Write-Host "  3. React Frontend Application (Port 3000)" -ForegroundColor White
Write-Host ""
Write-Host "Note: Serena MCP integration provides enhanced AI capabilities!" -ForegroundColor Yellow
Write-Host "Note: Browser automation is now integrated into the backend using autonomous agents!" -ForegroundColor Yellow
Write-Host ""
Write-Host "Each component will open in a separate command window." -ForegroundColor White
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""

# Set the base directory
$BASE_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $BASE_DIR

Write-Host "[INFO] Base directory: $BASE_DIR" -ForegroundColor Blue
Write-Host ""

# Pre-flight checks
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  PRE-FLIGHT CHECKS" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""

# Check if all required files exist
Write-Host "[INFO] Checking project structure..." -ForegroundColor Blue

if (-not (Test-Path "start-backend.ps1")) {
    Write-Host "[ERROR] start-backend.ps1 not found!" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path "start-frontend.ps1")) {
    Write-Host "[ERROR] start-frontend.ps1 not found!" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path "backend\main.py")) {
    Write-Host "[ERROR] Backend main.py not found!" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path "frontend\package.json")) {
    Write-Host "[ERROR] Frontend package.json not found!" -ForegroundColor Red
    exit 1
}

Write-Host "[SUCCESS] All required files found!" -ForegroundColor Green
Write-Host ""

# Check Python availability
Write-Host "[INFO] Checking Python installation..." -ForegroundColor Blue
try {
    $pythonVersion = py --version 2>&1
    Write-Host "[SUCCESS] Python is available:" -ForegroundColor Green
    Write-Host $pythonVersion -ForegroundColor White
} catch {
    Write-Host "[ERROR] Python is not installed or not in PATH!" -ForegroundColor Red
    Write-Host "Please install Python 3.8+ and ensure it's in your PATH." -ForegroundColor Red
    exit 1
}
Write-Host ""

# Check Node.js availability
Write-Host "[INFO] Checking Node.js installation..." -ForegroundColor Blue
try {
    $nodeVersion = node --version 2>&1
    Write-Host "[SUCCESS] Node.js is available:" -ForegroundColor Green
    Write-Host $nodeVersion -ForegroundColor White
} catch {
    Write-Host "[WARNING] Node.js not found! Frontend may not start." -ForegroundColor Yellow
    Write-Host "Please install Node.js from https://nodejs.org/" -ForegroundColor Yellow
}
Write-Host ""

# Check if ports are available (basic check)
Write-Host "[INFO] Checking if required ports are available..." -ForegroundColor Blue
$port24283 = Get-NetTCPConnection -LocalPort 24283 -ErrorAction SilentlyContinue
if ($port24283) {
    Write-Host "[WARNING] Port 24283 appears to be in use! Serena MCP server may fail to start." -ForegroundColor Yellow
}

$port8000 = Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue
if ($port8000) {
    Write-Host "[WARNING] Port 8000 appears to be in use! Backend may fail to start." -ForegroundColor Yellow
}

$port3000 = Get-NetTCPConnection -LocalPort 3000 -ErrorAction SilentlyContinue
if ($port3000) {
    Write-Host "[WARNING] Port 3000 appears to be in use! Frontend may fail to start." -ForegroundColor Yellow
}

Write-Host "[SUCCESS] Pre-flight checks completed!" -ForegroundColor Green
Write-Host ""

Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  STARTING SERVICES" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""

Write-Host "[INFO] Starting all services in separate windows..." -ForegroundColor Blue
Write-Host "Each service will open in its own command window." -ForegroundColor White
Write-Host "You can monitor each service individually." -ForegroundColor White
Write-Host ""

# Start Serena MCP Server
Write-Host "[INFO] 1/3 - Starting Serena MCP Server..." -ForegroundColor Blue
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd 'frontend\serena'; py scripts/mcp_server.py --transport sse --port 24283" -WindowStyle Normal
Start-Sleep -Seconds 3
Write-Host "[SUCCESS] Serena MCP server startup initiated in separate window" -ForegroundColor Green
Write-Host ""

# Start Backend Server
Write-Host "[INFO] 2/3 - Starting FastAPI Backend Server..." -ForegroundColor Blue
Start-Process powershell -ArgumentList "-NoExit", "-File", "start-backend.ps1" -WindowStyle Normal
Start-Sleep -Seconds 3
Write-Host "[SUCCESS] Backend startup initiated in separate window" -ForegroundColor Green
Write-Host ""

# Start Frontend Application
Write-Host "[INFO] 3/3 - Starting React Frontend Application..." -ForegroundColor Blue
Start-Process powershell -ArgumentList "-NoExit", "-File", "start-frontend.ps1" -WindowStyle Normal
Start-Sleep -Seconds 2
Write-Host "[SUCCESS] Frontend startup initiated in separate window" -ForegroundColor Green
Write-Host ""

Write-Host "[INFO] Browser automation is integrated into the backend!" -ForegroundColor Blue
Write-Host ""

Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  STARTUP COMPLETE" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "All services have been started in separate windows!" -ForegroundColor Green
Write-Host ""
Write-Host "Service URLs (allow 30-60 seconds for full startup):" -ForegroundColor White
Write-Host "  • Serena MCP:      http://localhost:24283" -ForegroundColor White
Write-Host "  • Backend API:     http://localhost:8000" -ForegroundColor White
Write-Host "  • API Docs:        http://localhost:8000/docs" -ForegroundColor White
Write-Host "  • Frontend App:    http://localhost:3000" -ForegroundColor White
Write-Host "  • Browser Automation: Integrated into backend (use 'go to google.com' etc.)" -ForegroundColor White
Write-Host ""
Write-Host "Service Windows:" -ForegroundColor Blue
Write-Host "  • Look for windows with 'Serena MCP', 'Agentic Backend' and 'Agentic Frontend'" -ForegroundColor White
Write-Host "  • Each service runs in its own window for easy monitoring" -ForegroundColor White
Write-Host "  • You can close individual services by closing their respective windows" -ForegroundColor White
Write-Host ""
Write-Host "Monitoring:" -ForegroundColor Blue
Write-Host "  • Check each service window for startup status and errors" -ForegroundColor White
Write-Host "  • Serena MCP should show 'Server running on port 24283'" -ForegroundColor White
Write-Host "  • Backend should show 'Uvicorn running on http://0.0.0.0:8000'" -ForegroundColor White
Write-Host "  • Frontend should show 'Local: http://localhost:3000'" -ForegroundColor White
Write-Host "  • Browser automation is integrated into the backend" -ForegroundColor White
Write-Host ""
Write-Host "To Stop All Services:" -ForegroundColor Yellow
Write-Host "  • Close each service window individually, OR" -ForegroundColor White
Write-Host "  • Press Ctrl+C in each service window, OR" -ForegroundColor White
Write-Host "  • Use Task Manager to end the processes if needed" -ForegroundColor White
Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "  TROUBLESHOOTING" -ForegroundColor Cyan
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "If any service fails to start:" -ForegroundColor White
Write-Host "  1. Check the individual service window for error messages" -ForegroundColor White
Write-Host "  2. Ensure all dependencies are installed:" -ForegroundColor White
Write-Host "     • Serena MCP: pip install -r frontend/serena/requirements.txt" -ForegroundColor White
Write-Host "     • Backend: pip install -r backend/requirements.txt" -ForegroundColor White
Write-Host "     • Frontend: npm install (in frontend directory)" -ForegroundColor White
Write-Host "     • Browser Automation: Integrated into backend" -ForegroundColor White
Write-Host "  3. Verify ports 24283, 8000 and 3000 are available" -ForegroundColor White
Write-Host "  4. Check Python and Node.js installations" -ForegroundColor White
Write-Host ""
Write-Host "For individual service startup, use:" -ForegroundColor Blue
Write-Host "  • Serena MCP: cd frontend/serena && py scripts/mcp_server.py --transport sse --port 24283" -ForegroundColor White
Write-Host "  • start-backend.ps1    - Backend only" -ForegroundColor White
Write-Host "  • start-frontend.ps1   - Frontend only" -ForegroundColor White
Write-Host "  • Browser automation is integrated into the backend" -ForegroundColor White
Write-Host ""
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host "Happy Development! 🚀" -ForegroundColor Green
Write-Host "================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press any key to exit this launcher window..." -ForegroundColor White
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")