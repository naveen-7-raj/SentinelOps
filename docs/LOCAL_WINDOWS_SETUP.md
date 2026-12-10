# SentinelOps — Local Windows Setup Guide

## 1. Install Python 3.12 (64-bit)
1. Download Python 3.12 from https://www.python.org/downloads/release/python-3128/ (or run `winget install --id Python.Python.3.12 --exact`).
2. During installation, check **"Add python.exe to PATH"** and install the `py` launcher.

## 2. Bootstrap the Environment
Open PowerShell in the `SentinelOps` root directory and run:
```powershell
.\scripts\setup_windows.ps1
.\.venv312\Scripts\Activate.ps1
python scripts\verify_environment.py
```

## 3. Generate Data, Train Models & Run Tests
```powershell
python -m src.simulation.incident_simulator
python -m src.preprocessing.data_processor
python -m src.preprocessing.feature_engineering
python -m src.visualization.exploratory_analysis
python -m src.models.train_models
pytest -v
```

## 4. Launch Backend & Dashboard
- **Terminal 1 (FastAPI)**:
  ```powershell
  .\scripts\run_backend.ps1
  ```
  Swagger UI: `http://127.0.0.1:8000/docs`
- **Terminal 2 (Streamlit)**:
  ```powershell
  .\scripts\run_dashboard.ps1
  ```

## 5. Troubleshooting
- **Execution Policy Error**: Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` in PowerShell.
- **`py -3.12` not found**: Re-run the Python 3.12 installer and ensure `py` launcher is selected.
