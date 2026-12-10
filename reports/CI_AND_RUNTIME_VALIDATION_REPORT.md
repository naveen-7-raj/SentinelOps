# SentinelOps — CI and Runtime Validation Report

**Date**: 2026-12-09  
**Repository**: https://github.com/naveen-7-raj/SentinelOps  
**GitHub Actions Run**: https://github.com/naveen-7-raj/SentinelOps/actions/runs/48492458477 (`15afaf51f58348c5565b5d66d51ddf5e2729bb07`)

---

## 1. GitHub Actions CI Results (**EXECUTED IN CI** / **RUNTIME VERIFIED IN CI**)

- **Workflow**: `SentinelOps CI` (`.github/workflows/ci.yml`) on `ubuntu-latest` with **Python 3.12**
- **Job 1 — `Unit & Integration Tests (Python 3.12)`** (ID `148966455604`): **completed — `success`**
  - Installed `requirements.txt`, ran `pip check`, `scripts/verify_environment.py`, and `pytest -v`.
- **Job 2 — `Data Pipeline & Model Training Smoke Run`** (ID `148966893424`): **completed — `success`**
  - Executed `incident_simulator`, `data_processor`, `feature_engineering`, and `train_models`.

## 2. Local Windows Runtime Status (**BLOCKED**)

- **Local Python**: Only `Python 3.14.6` is installed (`C:\Users\Naveen Raj\AppData\Local\Python\pythoncore-3.14-64`). Python 3.12 is not installed locally.
- **Local `pytest`, `uvicorn`, and `streamlit`**: **BLOCKED** locally until Python 3.12 is installed and `.\scripts\setup_windows.ps1` is run.
