# SentinelOps v0.3.0 — End-to-End Demo Guide

## 1. Local Startup (Windows PowerShell, `.venv312`)
```powershell
# Terminal 1 (FastAPI)
.\scripts\run_backend.ps1

# Terminal 2 (Streamlit)
.\scripts\run_dashboard.ps1
```
Open **http://localhost:8501**.

## 2. Multi-Service Demo Workflow
1. Select **Multi-Service** in the sidebar.
2. Inspect the **6 Service Health Cards** and **Service Dependency Topology**.
3. Use **Cross-Service Telemetry** to compare `database_service`, `payment_service`, and `api_gateway`.
4. Click **Investigate Latest Fault Window** → verify `primary_root_cause_service: database_service`, `cascading_failure_detected: True`, and `propagation_chain`.
5. Switch to **Remediation** to verify all actions remain simulated and require explicit human approval.
