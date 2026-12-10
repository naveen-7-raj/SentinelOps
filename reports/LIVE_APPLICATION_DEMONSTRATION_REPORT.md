# SentinelOps — Live Application Demonstration Report

**Date**: 2026-12-10  
**Environment**: Windows 11, Python `3.12.8` (`.venv312`)

---

## 1. Running Services
- **FastAPI Backend**: Running at `http://127.0.0.1:8000` (Swagger UI: `http://127.0.0.1:8000/docs`).
- **Streamlit Dashboard**: Running at `http://localhost:8501` (`HTTP 200`).

## 2. Live Demonstration Workflow (`INC-DEMO-01`)
- Created simulated `cpu_spike` incident `INC-DEMO-01` from `data/raw/incident_metadata.csv`.
- `POST /api/incidents/INC-DEMO-01/investigate` → `completed`, top hypothesis: `CPU Resource Saturation`.
- `POST /api/remediation/INC-DEMO-01-ACT-001/approve` → `approved` (persisted in `data/sentinelops.db`; simulated only).

## 3. Browser Visual Inspection
- Browser automation is unavailable in this environment (`DevToolsActivePort` not found); open `http://localhost:8501` in your browser to interact with the live dashboard.
