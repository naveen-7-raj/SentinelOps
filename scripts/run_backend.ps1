# Launch SentinelOps FastAPI Backend using .venv312
$venvPython = ".\.venv312\Scripts\python.exe"
if (-Not (Test-Path $venvPython)) {
    Write-Host "ERROR: .venv312 not found. Run .\scripts\setup_windows.ps1 first." -ForegroundColor Red
    exit 1
}

& $venvPython -c "import uvicorn, fastapi" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: FastAPI/Uvicorn not installed in .venv312. Run .\scripts\setup_windows.ps1." -ForegroundColor Red
    exit 1
}

Write-Host "Starting SentinelOps FastAPI backend at http://127.0.0.1:8000 ..." -ForegroundColor Cyan
& $venvPython -m uvicorn src.api.main:app --reload
