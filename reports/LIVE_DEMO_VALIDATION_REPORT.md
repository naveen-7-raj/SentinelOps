# SentinelOps — Live Demo Validation Report

**Date**: 2026-12-10  
**Repository**: https://github.com/naveen-7-raj/SentinelOps  
**Environment**: Windows 11, Python `3.12.8` (`.venv312`)

---

## 1. Live Backend & Dashboard Startup (**EXECUTED** & **RUNTIME VERIFIED**)
- **FastAPI (`uvicorn src.api.main:app --host 127.0.0.1 --port 8000`)**:
  - `GET /api/health` → `{"status":"ok","database_available":true,"dataset_available":true,"any_ml_model_ready":true,"agent_available":true}`
  - `GET /api/health/live` → `{"status":"alive"}`
  - `GET /api/health/ready` → `{"status":"ready","database_available":true}`
  - `GET /metrics` → HTTP `200` (Prometheus text format)
- **Streamlit (`streamlit run src/dashboard/app.py --server.port 8501 --server.headless true`)**:
  - `GET http://127.0.0.1:8501` → HTTP `200`

## 2. Live End-to-End Incident Workflow (**EXECUTED** & **RUNTIME VERIFIED**)
- Created `INC-LIVE-02` at `cpu_spike` timestamp from `data/raw/incident_metadata.csv`.
- `POST /api/incidents/INC-LIVE-02/investigate` → `investigation_status: completed`, top hypothesis: `CPU Resource Saturation`.
- `POST /api/remediation/INC-LIVE-02-ACT-001/approve` → `approval_status: approved` (simulated, persisted in SQLite; no OS commands executed).

## 3. Screenshots (**BLOCKED**)
- Browser automation (`browser` subagent) could not connect to Chrome (`DevToolsActivePort` not found; remote debugging not enabled in Chrome). No screenshots were captured.
