# Naveen Raj
**B.Tech Information Technology (3rd Year, Graduating 2028) | CGPA: 8.56**  
GitHub: https://github.com/naveen-7-raj  
Target Roles: AI/ML Engineer Intern | Machine Learning Engineer Intern | Applied AI Intern | Deep Learning Intern

---

## Professional Summary
Third-year B.Tech Information Technology undergraduate (CGPA 8.56) focused on building CPU-friendly, reproducible machine learning systems, FastAPI backends, and evidence-grounded AI investigation workflows.

## Technical Skills
- **Languages**: Python (3.12), SQL
- **ML & Data**: Scikit-learn, XGBoost, NumPy, Pandas, PyArrow, Joblib
- **Backend & UI**: FastAPI, SQLAlchemy 2.0, SQLite, Pydantic v2, Streamlit
- **Engineering & DevOps**: Pytest, Git, GitHub Actions CI, Structured Logging, Prometheus Metrics

## Education
**B.Tech in Information Technology** (Expected Graduation: 2028) — CGPA: **8.56**

## Projects

### SentinelOps — Autonomous AI Incident Investigator
*GitHub*: https://github.com/naveen-7-raj/SentinelOps
- Built a modular Python 3.12 incident investigation platform combining synthetic time-series telemetry (`5,500` records, 5 fault scenarios) with causal rolling feature engineering (`18` features) and chronological 70/15/15 splitting to prevent data leakage.
- Trained and compared **Isolation Forest**, **Random Forest**, and **XGBoost (`hist`)** on CPU-only hardware, selecting XGBoost via validation Macro F1 (`0.3922` on simulated-data validation split) with `joblib` artifact serialization.
- Implemented a deterministic **AI Investigation Engine** with 6 read-only evidence tools, supporting/contradicting hypothesis ranking, `insufficient_evidence` fallback, and mandatory human-in-the-loop (HITL) remediation approval.
- Exposed a **FastAPI** + **SQLite** backend (`/api/health/{live,ready}`, `/metrics`, `X-Request-ID` logging) and **Streamlit** dashboard, verified by **44 passing `pytest` tests** and Python 3.12 GitHub Actions CI.

### InspectAI
*GitHub*: https://github.com/naveen-7-raj/InspectAI
- Public AI/ML repository hosted on GitHub (see repository for full implementation details).
