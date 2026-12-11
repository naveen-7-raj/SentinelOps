# SentinelOps — Technical Interview Preparation (v0.3.0)

## 1. Architecture & Multi-Service Design
- **How does multi-service root-cause analysis avoid blaming a downstream symptom?** `MultiServiceInvestigator` combines temporal precedence (earliest abnormal timestamp) with `ServiceTopology` dependency direction (leaf/downstream services with no abnormal dependencies score higher than upstream callers).
- **Why FastAPI + SQLite + Streamlit?** FastAPI provides Pydantic v2 validation and `/docs`; SQLite + SQLAlchemy 2.0 gives zero-config local persistence with `SQLAlchemyError` rollback; Streamlit enables rapid modular UI (`src/dashboard/components/`).

## 2. ML & Data Leakage Prevention
- **How do you prevent data leakage?** Chronological 70/15/15 split by timestamp *before* computing causal rolling/diff features; `timestamp`, `service_name`, and labels excluded from `X`; `SimpleImputer` and `StandardScaler` fit on `train` only.
- **Why report Macro F1?** Class imbalance (`normal` ~85%) makes raw accuracy misleading; Macro F1 weights every fault class equally.

## 3. Safety & Limitations
- **How is remediation kept safe?** `RemediationRecommendation` enforces `requires_human_approval=True`, `repository.py` blocks invalid state transitions, and no OS/shell commands exist.
