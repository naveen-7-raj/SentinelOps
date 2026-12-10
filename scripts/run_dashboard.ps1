# Launch SentinelOps Streamlit Dashboard using .venv312
$venvPython = ".\.venv312\Scripts\python.exe"
if (-Not (Test-Path $venvPython)) {
    Write-Host "ERROR: .venv312 not found. Run .\scripts\setup_windows.ps1 first." -ForegroundColor Red
    exit 1
}

& $venvPython -c "import streamlit" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "ERROR: Streamlit not installed in .venv312. Run .\scripts\setup_windows.ps1." -ForegroundColor Red
    exit 1
}

Write-Host "Starting SentinelOps Streamlit dashboard..." -ForegroundColor Cyan
& $venvPython -m streamlit run src/dashboard/app.py
