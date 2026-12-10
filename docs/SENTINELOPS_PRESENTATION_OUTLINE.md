# SentinelOps — 8-Slide Presentation Outline

1. **Title & Problem**: SentinelOps — Autonomous AI Incident Investigator; solving manual triage and alert fatigue.
2. **Real-World Motivation**: Correlating multi-metric telemetry under time pressure without risking unsafe automated actions.
3. **System Architecture**: Mermaid diagram (`Simulation` → `Preprocessing` → `ML / Agent` → `FastAPI + SQLite` → `Streamlit`).
4. **ML & Anomaly Detection**: Isolation Forest + Random Forest + XGBoost (`hist`), chronological 70/15/15 split, zero leakage.
5. **Investigation Workflow**: 6 read-only tools, supporting/contradicting evidence, `insufficient_evidence` fallback.
6. **Human-Approved Remediation**: Simulated actions, `requires_human_approval=True`, state-transition guards.
7. **Monitoring, Testing & Decisions**: `X-Request-ID` logs, `/metrics`, `/api/health/{live,ready}`, Python 3.12 GitHub Actions CI.
8. **Limitations & Future Scope**: Synthetic single-service data, local single-user scope, future overlapping faults / local LLM.
