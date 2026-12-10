# SentinelOps — Reproducible Setup Report

**Date**: 2026-12-09  
**Phase**: Reproducible Windows Setup & Developer Onboarding  
**Status**: Scripts & Docs Created (**Static Inspection Only**; Runtime **BLOCKED** pending Python 3.12)

---

## 1. Files Created
- `scripts/setup_windows.ps1`
- `scripts/verify_environment.py`
- `scripts/run_backend.ps1`
- `scripts/run_dashboard.ps1`
- `docs/LOCAL_WINDOWS_SETUP.md`

## 2. Reproducibility Audit (Static Inspection)
- **Random Seeds**: `seed=42` used consistently in `incident_simulator.py` and `train_models.py`.
- **Output Paths**: Predictable paths (`data/raw/`, `data/processed/`, `models/`, `reports/`), all appropriately excluded in `.gitignore`.
- **Environment Isolation**: `.venv312` is isolated from existing `.venv` (Python 3.14.6).

## 3. Remaining Blockers
- Python 3.12 is not installed in the current environment, so `setup_windows.ps1`, `verify_environment.py`, and runtime execution have not been run yet.
