# SentinelOps Windows Bootstrap Script (Python 3.12)
$ErrorActionPreference = "Stop"

Write-Host "=== SentinelOps Windows Setup ===" -ForegroundColor Cyan

# 1. Detect Python 3.12 via py launcher (never fall back to 3.14)
try {
    $py312Version = & py -3.12 --version 2>&1
    if ($LASTEXITCODE -ne 0) { throw "Python 3.12 not found." }
    Write-Host "Found: $py312Version" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Python 3.12 is required but was not found via 'py -3.12'." -ForegroundColor Red
    Write-Host "Install Python 3.12 (64-bit) from: https://www.python.org/downloads/release/python-3128/" -ForegroundColor Yellow
    exit 1
}

# 2. Create .venv312 if it does not exist (preserve existing .venv)
if (-Not (Test-Path ".venv312")) {
    Write-Host "Creating virtual environment .venv312..."
    & py -3.12 -m venv .venv312
    if ($LASTEXITCODE -ne 0) { exit 1 }
} else {
    Write-Host "Existing .venv312 found. Preserving it."
}

$venvPython = ".\.venv312\Scripts\python.exe"
if (-Not (Test-Path $venvPython)) {
    Write-Host "ERROR: $venvPython not found." -ForegroundColor Red
    exit 1
}

# 3. Upgrade pip and install requirements.txt
Write-Host "Upgrading pip..."
& $venvPython -m pip install --upgrade pip
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "Installing dependencies from requirements.txt..."
& $venvPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "Running pip check..."
& $venvPython -m pip check
if ($LASTEXITCODE -ne 0) { exit 1 }

# 4. Verify essential imports
Write-Host "Verifying essential Python imports..."
& $venvPython -c "import numpy, pandas, sklearn, xgboost, fastapi, sqlalchemy, pydantic, streamlit, requests, joblib, pytest; print('All essential imports succeeded.')"
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "=== SentinelOps .venv312 setup completed successfully ===" -ForegroundColor Green
