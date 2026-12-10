# SentinelOps — Technical Demonstration Guide

> **Note**: Local Windows execution requires **Python 3.12** (currently pending local installation; CI is verified on Python 3.12).

## 1. Prerequisites & Startup
```powershell
.\scripts\setup_windows.ps1
.\.venv312\Scripts\Activate.ps1
python -m src.simulation.incident_simulator
python -m src.preprocessing.data_processor
python -m src.preprocessing.feature_engineering
python -m src.models.train_models
```
Launch Backend (Terminal 1): `.\scripts\run_backend.ps1`  
Launch Dashboard (Terminal 2): `.\scripts\run_dashboard.ps1`

## 2. Demonstration Scenarios
1. **CPU Utilization Spike (`cpu_spike`)** *(Implemented)*: High `cpu_usage` + elevated `api_latency_ms` → `CPU Resource Saturation`.
2. **Memory Exhaustion (`memory_leak`)** *(Implemented)*: Steady `memory_usage` climb → `Memory Leak or Exhaustion`.
3. **Database Connection Exhaustion (`db_connection_exhaustion`)** *(Implemented)*: `db_connections` near pool limit + latency/errors → `Database Connection Pool Exhaustion`.
4. **Abnormal Service Latency / Error Surge (`api_latency_degradation`, `error_rate_spike`)** *(Implemented)*: Elevated `api_latency_ms` / `error_rate` → `API Service Degradation`.
5. **Simultaneous Multi-Service Cascading Anomalies** *(Proposed)*: Current `schedule_incidents()` schedules non-overlapping windows; simultaneous cascading faults are a proposed extension.

## 3. Demo Sequence
1. **Overview**: Show subsystem health (`Backend`, `Database`, `Dataset`, `ML Models`, `Agent`).
2. **Telemetry**: Inspect time-series charts.
3. **Incidents**: Filter by severity/status and select an incident.
4. **Investigation**: Click **Run AI Investigation** → inspect collected evidence, supporting/contradicting evidence, and ranked hypotheses.
5. **Remediation**: Click **Approve** or **Reject** (updates SQLite `approval_status` only; no OS commands executed).
