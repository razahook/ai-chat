# PowerShell Script to Start FastAPI Backend
# AI Multi-Model Web Application Backend Starter

Write-Host "===========================================" -ForegroundColor Cyan
Write-Host "  FastAPI Backend Startup Script" -ForegroundColor Cyan
Write-Host "  AI Multi-Model Web Application v2.0.0" -ForegroundColor Cyan
Write-Host "===========================================" -ForegroundColor Cyan
Write-Host ""

# Change to backend directory
Write-Host "[INFO] Changing to backend directory..." -ForegroundColor Blue
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $scriptDir "backend"
Set-Location $backendDir

# Check if we're in the correct directory
if (-not (Test-Path "main.py")) {
    Write-Host "[ERROR] main.py not found in backend directory!" -ForegroundColor Red
    Write-Host "[ERROR] Expected location: backend\main.py" -ForegroundColor Red
    Write-Host "[ERROR] Please check the project structure." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "[INFO] Found main.py" -ForegroundColor Green
Write-Host ""

# Check if Python is available
try {
    $pythonVersion = py --version 2>&1
    Write-Host "[INFO] Python version check:" -ForegroundColor Blue
    Write-Host $pythonVersion -ForegroundColor White
} catch {
    Write-Host "[ERROR] Python is not installed or not in PATH!" -ForegroundColor Red
    Write-Host "[ERROR] Please install Python 3.8+ and ensure it's in your PATH." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host ""

# Check if required files exist
Write-Host "[INFO] Checking backend dependencies..." -ForegroundColor Blue

$requiredFiles = @("main.py", "requirements.txt")
foreach ($file in $requiredFiles) {
    if (Test-Path $file) {
        Write-Host "[SUCCESS] Found $file" -ForegroundColor Green
    } else {
        Write-Host "[WARNING] $file not found" -ForegroundColor Yellow
    }
}

Write-Host ""

# Check if virtual environment exists
$venvPath = Join-Path $scriptDir "browser_agent_env_new"
if (Test-Path $venvPath) {
    Write-Host "[INFO] Found virtual environment: $venvPath" -ForegroundColor Blue
    Write-Host "[INFO] Using virtual environment Python executable..." -ForegroundColor Blue
    
    # Use virtual environment Python directly
    $pythonExe = Join-Path $venvPath "Scripts\python.exe"
    if (Test-Path $pythonExe) {
        Write-Host "[SUCCESS] Virtual environment Python found" -ForegroundColor Green
    } else {
        Write-Host "[WARNING] Could not find virtual environment Python" -ForegroundColor Yellow
        $pythonExe = "py"
    }
} else {
    Write-Host "[WARNING] Virtual environment not found at: $venvPath" -ForegroundColor Yellow
    Write-Host "[INFO] Using system Python (py launcher)" -ForegroundColor Blue
    $pythonExe = "py"
}

Write-Host ""

Write-Host "[INFO] Starting FastAPI development server..." -ForegroundColor Blue
Write-Host "[INFO] Backend will start on: http://localhost:8000" -ForegroundColor White
Write-Host "[INFO] API docs will be available at: http://localhost:8000/docs" -ForegroundColor White
Write-Host ""
Write-Host "[INFO] Press Ctrl+C to stop the development server" -ForegroundColor Yellow
Write-Host "===========================================" -ForegroundColor Cyan
Write-Host ""

# Start the FastAPI development server
try {
    & $pythonExe main.py
} catch {
    Write-Host ""
    Write-Host "[ERROR] Failed to start FastAPI development server!" -ForegroundColor Red
    Write-Host "[ERROR] Common issues:" -ForegroundColor Red
    Write-Host "[ERROR] - Port 8000 might be in use" -ForegroundColor Red
    Write-Host "[ERROR] - Missing dependencies (try: pip install -r requirements.txt)" -ForegroundColor Red
    Write-Host "[ERROR] - Python version incompatibility" -ForegroundColor Red
    Write-Host ""
    Write-Host "[INFO] Try running: pip install -r requirements.txt" -ForegroundColor Blue
    Write-Host "[INFO] Or check the error messages above" -ForegroundColor Blue
}

Write-Host ""
Write-Host "===========================================" -ForegroundColor Cyan
Write-Host "Press any key to exit..." -ForegroundColor White
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")