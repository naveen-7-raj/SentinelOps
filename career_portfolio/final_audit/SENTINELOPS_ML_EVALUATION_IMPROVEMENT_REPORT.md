# SentinelOps — ML Evaluation Improvement Report

**Date**: 2026-12-10  
**Environment**: Windows 11, Python `3.12.8` (`.venv312`, CPU-only)

---

## 1. What Was Implemented (`src/models/train_models.py`)
1. **`DummyClassifier` Baseline** (`strategy="most_frequent"`, `random_state=42`): Fit on `X_train_scaled` only; evaluated on `validation` and `test`.
2. **Validation-Only XGBoost Tuning**: 4-config CPU-friendly grid (`max_depth` ∈ {4,6,8}, `learning_rate` ∈ {0.05,0.1}, `n_estimators` ∈ {150,200}) selected strictly on validation Macro F1.

## 2. Actual Before-and-After Metrics (`reports/model_comparison.csv`)

| Model | Val Accuracy | Val Macro F1 | Val Weighted F1 |
| --- | --- | --- | --- |
| `dummy_most_frequent` | `0.7942` | `0.2951` | `0.7031` |
| `random_forest` | `0.8850` | `0.3689` | `0.8783` |
| `xgboost_classifier` (before tuning) | — | `0.3922` | — |
| `xgboost_classifier` (after tuning) | `0.8838` | **`0.3933`** | `0.8849` |

- **Data Leakage**: Zero leakage—`SimpleImputer`, `StandardScaler`, `LabelEncoder`, and all models fit on `X_train` only; test set evaluated once after selection.
- **Tests**: `pytest -v` → **44 passed, 0 failed, 2 warnings in 18.50s**.
- **Screenshots**: Still `0` captured (`demo/screenshots/` empty; see `docs/MANUAL_SCREENSHOT_CHECKLIST.md`).
