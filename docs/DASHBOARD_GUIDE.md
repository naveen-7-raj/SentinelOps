# SentinelOps — Streamlit Dashboard Guide

## 1. Architecture

- `src/dashboard/app.py`: Main dark-themed Streamlit application (`SENTINELOPS`).
- `src/dashboard/api_client.py`: `SentinelOpsClient` wrapping `requests` with timeout, connection error, and JSON validation.
- `src/dashboard/components/`:
  - `sidebar.py`: Navigation (`Overview`, `Telemetry`, `Incidents`, `Investigation`, `Remediation`) and backend URL configuration.
  - `metric_cards.py`: System health & operational KPIs (displays `"Unavailable"` when offline).
  - `telemetry_charts.py`: Time-series line charts for 6 key metrics.
  - `incident_table.py`: Filterable incident table and detail inspector.
  - `investigation_view.py`: Triggers `POST /api/incidents/{id}/investigate` and renders evidence & candidate hypotheses.
  - `remediation_panel.py`: Human-in-the-loop Approve/Reject controls.

## 2. Local Startup Commands (Windows PowerShell)

Start the FastAPI backend in terminal 1:
```powershell
uvicorn src.api.main:app --reload
```

Start the Streamlit dashboard in terminal 2:
```powershell
streamlit run src/dashboard/app.py
```
