# SentinelOps — Day 2 Model Training Report

**Date**: 2026-12-09  
**Phase**: Day 2 — Phase 3 (ML Model Development and Training)  
**Status**: Code Implemented | Execution **BLOCKED** (Python unavailable in sandbox)

---

## 1. Environment & Dataset Validation Status

- **Python Check**: `.venv` (`False`), `.venv\Scripts\python.exe` (`False`), `python --version` (`The file cannot be accessed by the system`).
- **Dataset Check**: `data/processed/train.csv` (`False`).
- **Training Status**: **BLOCKED** in this sandbox environment. No models were trained here and no metrics are reported.

## 2. Models Implemented (`src/models/`)

1. **Isolation Forest** (`src/models/train_models.py`): Unsupervised anomaly detection trained on `X_train_scaled` only (no labels used during `.fit()`), `contamination=0.08`, `n_estimators=150`, `n_jobs=-1`.
2. **Random Forest Classifier**: Supervised multi-class `incident_type` classifier with `class_weight="balanced"`, `n_estimators=150`, `max_depth=16`, `n_jobs=-1`.
3. **XGBoost Classifier**: Supervised multi-class `incident_type` classifier with `tree_method="hist"`, `n_estimators=150`, `max_depth=6`, `learning_rate=0.1`, `sample_weight` balanced, `n_jobs=-1`.

## 3. Model Selection & Leakage Prevention

- **Selection Method**: Best supervised model is selected using **validation Macro F1** (`select_best` in `train_models.py`). The test set is used only for final evaluation after selection.
- **Leakage Prevention**:
  - `timestamp`, `incident_type`, and `is_anomaly` are strictly excluded from `X` (`load_feature_columns()` raises `ValueError` if any appear).
  - `SimpleImputer(strategy="median")` and `StandardScaler` are fit on `X_train` only.
  - Chronological splits are preserved without shuffling.

## 4. Known Limitations

- `xgboost` and `joblib` were added to `requirements.txt` and must be installed locally.
- Training, artifact generation (`models/*.joblib`), and `pytest` must be executed locally.

## 5. Exact Local Windows PowerShell Commands

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m src.simulation.incident_simulator
python -m src.preprocessing.data_processor
python -m src.preprocessing.feature_engineering
python -m src.models.train_models
pytest
```
