# SentinelOps — Recruiter Demo Walkthrough (5–7 Minutes)

> **Status**: Pending local Python 3.12 runtime verification; CI-verified on Python 3.12 (`ubuntu-latest`).

1. **Opening (0:00–0:45)**: Explain alert fatigue and manual metric correlation during infrastructure incidents, and how SentinelOps automates evidence gathering with a human-in-the-loop safety gate.
2. **Architecture (0:45–1:30)**: Walk through `src/simulation/` → `src/preprocessing/` → `src/models/` & `src/agent/` → `src/database/` (SQLite) → `src/api/` (FastAPI) → `src/dashboard/` (Streamlit).
3. **Incident Simulation (1:30–2:15)**: Introduce `cpu_spike` or `db_connection_exhaustion` from `src/simulation/incident_simulator.py` (5,500 1-minute rows, diurnal patterns, AR(1) noise).
4. **Investigation & Root Cause (2:15–3:45)**: Show `InvestigationEngine` calling 6 read-only tools (`tools.py`), ranking hypotheses with supporting/contradicting evidence, or returning `insufficient_evidence`.
5. **Human-Approved Remediation (3:45–4:45)**: Demonstrate `Approve` / `Reject` in the Streamlit UI (`POST /api/remediation/{action_id}/approve`), updating SQLite `approval_status` without executing OS commands.
6. **Observability & Trade-offs (4:45–6:00)**: Show `X-Request-ID` correlation logging, `/api/health/{live,ready}`, `/metrics` Prometheus exposition, and honest limitations (synthetic data, local single-user scope).
