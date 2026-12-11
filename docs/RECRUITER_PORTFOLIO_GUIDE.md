# SentinelOps — Recruiter Portfolio Guide (v0.3.0)

**Official Release**: https://github.com/naveen-7-raj/SentinelOps/releases/tag/v0.3.0  
**Repository**: https://github.com/naveen-7-raj/SentinelOps

## 30-Second Summary
**SentinelOps** is a CPU-friendly, local-first AI incident investigation platform. It simulates both single-service and 6-service interconnected telemetry, detects anomalies and incident types with leakage-free ML models, traces cascading failures across a service dependency DAG, and enforces human-in-the-loop (HITL) approval before any simulated remediation.

## Verified Evidence
- **Automated Tests**: **68 passed, 0 failed, 0 skipped** (`pytest -q`, Python 3.12.8 & GitHub Actions CI).
- **Single-Service ML**: `random_forest` (`0.6645` Val / `0.7103` Test Macro F1) vs. `dummy_most_frequent` (`0.3063` Test Macro F1).
- **Multi-Service Intelligence**: 6-service DAG (`ServiceTopology`), hop-delayed fault propagation, `MultiServiceInvestigator`, `/api/multi-service/*`, and Streamlit **Multi-Service** tab.
