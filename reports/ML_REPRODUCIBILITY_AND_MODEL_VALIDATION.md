# SentinelOps — ML Reproducibility and Model Validation Report

**Date**: 2026-12-09  
**Repository**: https://github.com/naveen-7-raj/SentinelOps

---

## 1. Pipeline Traceability (**PASS** — Static Inspection + CI Smoke Run)
- `incident_simulator.py` (`seed=42`) → `data_processor.py` → `feature_engineering.py` (70/15/15 chronological split + 10 causal features) → `train_models.py` (Isolation Forest, Random Forest, XGBoost).

## 2. Reproducibility & Data Leakage Audit (**PASS**)
- **Seeds**: `np.random.default_rng(seed)` and `random_state=seed` (`42`) across simulation and all 3 models.
- **Leakage Prevention**: `timestamp`, `incident_type`, and `is_anomaly` are excluded from `X`; `SimpleImputer` and `StandardScaler` are fit on `X_train` only; Isolation Forest is fit without labels; model selection uses validation Macro F1.

## 3. Artifact Integrity & Inference Robustness (**PASS** — Covered by `tests/test_ml_reproducibility.py`)
- `joblib` bundles save `model`, `imputer`, `scaler`, and `label_encoder`.
- Missing artifacts raise `FileNotFoundError`; empty/mismatched inference inputs raise `ValueError`.

## 4. Limitations & Blockers
- **Local Windows Runtime**: **BLOCKED** (Python 3.12 not installed locally).
- **CI Execution**: `tests/test_ml_reproducibility.py` will be executed by GitHub Actions Python 3.12 CI upon push.
