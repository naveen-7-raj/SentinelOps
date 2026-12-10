# SentinelOps — Architecture Explanation Script

## Spoken Overview
"SentinelOps is a modular, CPU-friendly Python platform. On the left, `incident_simulator.py` generates realistic 1-minute telemetry, and `feature_engineering.py` computes 10 causal rolling features inside a strict 70/15/15 chronological split. Our ML layer trains Isolation Forest, Random Forest, and XGBoost (`hist`), selecting the best classifier by validation Macro F1. When an incident is investigated, `InvestigationEngine` uses 6 read-only tools to gather evidence, rank root-cause hypotheses, and propose simulated remediations that require explicit human approval in FastAPI + SQLite + Streamlit."

## Likely Follow-Up Questions
- **Why SQLite instead of Postgres?** Zero-configuration local persistence for a single-user Windows laptop, abstracted behind SQLAlchemy 2.0 ORM so it can migrate later.
- **How do you prevent data leakage?** Split chronologically *before* rolling features, exclude `timestamp` and labels from `X`, and fit `SimpleImputer`/`StandardScaler` on `X_train` only.
