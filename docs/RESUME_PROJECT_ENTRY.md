# SentinelOps — Resume Project Entry (v0.3.0)

**Project Title**: SentinelOps — Autonomous AI Incident Investigator  
**Repository**: https://github.com/naveen-7-raj/SentinelOps  
**Release**: https://github.com/naveen-7-raj/SentinelOps/releases/tag/v0.3.0  
**Tech Stack**: Python 3.12, FastAPI, SQLite, SQLAlchemy 2.0, Scikit-learn, XGBoost, Pydantic v2, Streamlit, Pytest, GitHub Actions

## ATS-Friendly Resume Bullets
- Engineered **SentinelOps**, a modular Python 3.12 incident investigation platform supporting both single-service (`5,500` rows) and 6-service DAG telemetry simulation with hop-delayed cascading fault propagation.
- Built a leakage-free chronological ML pipeline (**DummyClassifier**, **Isolation Forest**, **Random Forest**, **XGBoost**) achieving `0.6645` Val / `0.7103` Test Macro F1 (vs. `0.3063` Dummy baseline) and exposing live `POST /api/predict` inference with feature-importance explanations.
- Developed a dependency-aware **Investigation Engine** (`MultiServiceInvestigator`) that ranks root-cause services using temporal precedence and graph traversal while enforcing human-in-the-loop (HITL) approval for all simulated remediations.
- Delivered a **FastAPI** + **SQLite** backend (`/api/health/{live,ready}`, `/metrics`, `/api/multi-service/*`, `X-Request-ID` logging) and **Streamlit** dashboard, verified by **68 passing `pytest` tests** and Python 3.12 GitHub Actions CI.
