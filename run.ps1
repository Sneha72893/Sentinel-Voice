# Sentinel Voice - one-command launcher (Windows)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root

Write-Host ""
Write-Host "=== Sentinel Voice ===" -ForegroundColor Cyan
Write-Host ""

# --- Frontend build (once) ---
$distIndex = Join-Path $Root "frontend\dist\index.html"
if (-not (Test-Path $distIndex)) {
    Write-Host "[1/3] Building frontend..." -ForegroundColor Yellow
    Set-Location (Join-Path $Root "frontend")
    if (-not (Test-Path "node_modules")) {
        npm install
    }
    npm run build
    Set-Location $Root
} else {
    Write-Host "[1/3] Frontend already built - skipping" -ForegroundColor DarkGray
}

# --- Backend venv + deps ---
Write-Host "[2/3] Preparing backend..." -ForegroundColor Yellow
Set-Location (Join-Path $Root "backend")
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt -q

# --- Start single server ---
Write-Host "[3/3] Starting app..." -ForegroundColor Yellow
Write-Host ""
Write-Host "  Open in browser:  http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "  API docs:         http://127.0.0.1:8000/docs" -ForegroundColor DarkGray
Write-Host "  Press Ctrl+C to stop" -ForegroundColor DarkGray
Write-Host ""

uvicorn app.main:app --host 0.0.0.0 --port 8000
