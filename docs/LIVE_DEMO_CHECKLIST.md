# SentinelOps — Live Demo Checklist

> **Status**: Pending local Python 3.12 runtime verification.

## Pre-Demo Checks
- [ ] `py -3.12 --version` succeeds
- [ ] `.\.venv312\Scripts\Activate.ps1` activated
- [ ] `python scripts\verify_environment.py` exits `0`
- [ ] `data/processed/telemetry_dataset.csv` and `models/*.joblib` generated

## Startup & Live Flow
- [ ] Terminal 1: `.\scripts\run_backend.ps1` → verify `http://127.0.0.1:8000/docs`
- [ ] Terminal 2: `.\scripts\run_dashboard.ps1` → verify `Overview` shows `Online`
- [ ] Select an incident → click **Run AI Investigation** → inspect evidence & hypotheses
- [ ] Approve or Reject a simulated remediation → verify status persists

## Troubleshooting & Shutdown
- If dashboard shows `Backend unavailable`, confirm Terminal 1 (`uvicorn`) is running on port `8000`.
- Press `Ctrl+C` in both terminals to shut down cleanly.
