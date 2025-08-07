# PowerShell Script to Start React Frontend
# AI Multi-Model Web Application Frontend Starter

Write-Host "===========================================" -ForegroundColor Cyan
Write-Host "  React Frontend Startup Script" -ForegroundColor Cyan
Write-Host "  AI Multi-Model Web Application v2.0.0" -ForegroundColor Cyan
Write-Host "===========================================" -ForegroundColor Cyan
Write-Host ""

# Change to frontend directory
Write-Host "[INFO] Changing to frontend directory..." -ForegroundColor Blue
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$frontendDir = Join-Path $scriptDir "frontend"
Set-Location $frontendDir

# Check if we're in the correct directory
if (-not (Test-Path "package.json")) {
    Write-Host "[ERROR] package.json not found in frontend directory!" -ForegroundColor Red
    Write-Host "[ERROR] Expected location: frontend\package.json" -ForegroundColor Red
    Write-Host "[ERROR] Please check the project structure." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "[INFO] Found package.json" -ForegroundColor Green
Write-Host ""

# Check if Node.js is available
try {
    $nodeVersion = node --version 2>&1
    Write-Host "[INFO] Node.js version check:" -ForegroundColor Blue
    Write-Host $nodeVersion -ForegroundColor White
} catch {
    Write-Host "[ERROR] Node.js is not installed or not in PATH!" -ForegroundColor Red
    Write-Host "[ERROR] Please install Node.js from https://nodejs.org/" -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host ""

# Check if npm is available
try {
    $npmVersion = npm --version 2>&1
    Write-Host "[INFO] npm version check:" -ForegroundColor Blue
    Write-Host $npmVersion -ForegroundColor White
} catch {
    Write-Host "[ERROR] npm not available!" -ForegroundColor Red
    Write-Host "[ERROR] Please reinstall Node.js with npm included." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host ""

Write-Host "[INFO] Starting React development server..." -ForegroundColor Blue
Write-Host "[INFO] Frontend will start on: http://localhost:3000" -ForegroundColor White
Write-Host "[INFO] The browser should open automatically" -ForegroundColor White
Write-Host ""
Write-Host "[INFO] Press Ctrl+C to stop the development server" -ForegroundColor Yellow
Write-Host "===========================================" -ForegroundColor Cyan
Write-Host ""

# Start the React development server
try {
    npm start
} catch {
    Write-Host ""
    Write-Host "[ERROR] Failed to start React development server!" -ForegroundColor Red
    Write-Host "[ERROR] Common issues:" -ForegroundColor Red
    Write-Host "[ERROR] - Port 3000 might be in use" -ForegroundColor Red
    Write-Host "[ERROR] - Missing dependencies (try: npm install)" -ForegroundColor Red
    Write-Host "[ERROR] - Node.js version incompatibility" -ForegroundColor Red
    Write-Host ""
    Write-Host "[INFO] Try running: npm install" -ForegroundColor Blue
    Write-Host "[INFO] Or check the error messages above" -ForegroundColor Blue
}

Write-Host ""
Write-Host "===========================================" -ForegroundColor Cyan
Write-Host "Press any key to exit..." -ForegroundColor White
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown") 