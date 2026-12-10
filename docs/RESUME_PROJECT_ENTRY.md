# SentinelOps — Resume Project Entry

**Project Title**: SentinelOps — Autonomous AI Incident Investigator  
**One-Line Description**: CPU-friendly infrastructure telemetry monitoring, ML anomaly detection, deterministic root-cause analysis, and human-approved remediation platform.  
**Repository**: https://github.com/naveen-7-raj/SentinelOps  
**Tech Stack**: Python 3.12, FastAPI, SQLite, SQLAlchemy 2.0, Scikit-learn, XGBoost, Pydantic v2, Streamlit, Pytest, GitHub Actions

## ATS-Friendly Resume Bullets
- Engineered **SentinelOps**, a modular Python 3.12 incident investigation platform combining synthetic time-series simulation (`5,500` records, 5 fault scenarios) with causal rolling feature engineering (`18` features) and strict chronological 70/15/15 splitting to prevent data leakage.
- Trained and compared **Isolation Forest**, **Random Forest**, and **XGBoost (`hist`)** on CPU-only hardware, selecting XGBoost via validation Macro F1 (`0.3922`) with reproducible `joblib` artifact serialization.
- Built a deterministic **AI Investigation Engine** with 6 read-only evidence tools, supporting/contradicting hypothesis ranking, `insufficient_evidence` fallback, and mandatory human-in-the-loop (HITL) remediation approval.
- Exposed a **FastAPI** + **SQLite** backend (`/api/health/{live,ready}`, `/metrics` Prometheus exposition, `X-Request-ID` correlation logging) and a **Streamlit** dashboard, verified by **44 passing `pytest` tests** and Python 3.12 GitHub Actions CI.

## 30-Second Interview Pitch
> "I built SentinelOps to tackle alert fatigue and slow manual triage during infrastructure incidents. It simulates multi-metric telemetry, detects anomalies with CPU-friendly ML models, and runs a deterministic investigation engine that gathers evidence, ranks root-cause hypotheses, and proposes simulated remediations gated by human approval—all backed by FastAPI, SQLite, Streamlit, and 44 automated tests."
