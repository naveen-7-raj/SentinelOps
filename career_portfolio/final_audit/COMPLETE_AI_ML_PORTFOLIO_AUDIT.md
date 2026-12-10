# Complete AI/ML Portfolio Audit

**Date**: 2026-12-10  
**Candidate**: Naveen Raj (B.Tech IT, 3rd Year, CGPA 8.56)

---

## 1. SentinelOps (`https://github.com/naveen-7-raj/SentinelOps`) — **VERIFIED**
- **Architecture & Engineering**: Clean layered DAG (`simulation` → `preprocessing` → `models` / `agent` → `database` → `api` → `dashboard`), centralized `Settings`, `X-Request-ID` logging, `/metrics`, **44 passing `pytest` tests**, Python `3.12.8` local + GitHub Actions CI.
- **ML Pipeline**: Chronological 70/15/15 split, zero data leakage, Isolation Forest + Random Forest + XGBoost (`hist`), XGBoost selected at **0.3922 validation Macro F1** on simulated data.
- **Key Weakness (P1)**: Validation Macro F1 (`0.3922`) is relatively low due to class imbalance and default hyperparameters; no `DummyClassifier` baseline comparison is logged in `model_comparison.csv`, and `demo/screenshots/` is empty.

## 2. InspectAI (`https://github.com/naveen-7-raj/InspectAI`) — **UNVERIFIED**
- `InspectAI` is not cloned in this workspace, so its internal code, CWRU/Paderborn splits, CORAL domain adaptation, and metrics were **not inspected** here. No findings or metrics are fabricated.
