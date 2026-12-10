# SentinelOps Improvement Roadmap

## P1 — High Priority (CPU-Only, No Paid APIs)
1. **Add `DummyClassifier` Baseline** (`src/models/train_models.py`): Include a majority-class/stratified `DummyClassifier` in `reports/model_comparison.csv` so recruiters can immediately see lift over a naive baseline.
2. **Tune Class Imbalance & Hyperparameters** (`src/models/train_models.py`): Improve XGBoost/Random Forest Macro F1 above `0.3922` using validation-only tuning (e.g., `max_depth`, `n_estimators`, `scale_pos_weight` / class weights) without touching the test set.
3. **Capture 6 Live Screenshots** (`docs/MANUAL_SCREENSHOT_CHECKLIST.md` → `demo/screenshots/`): Add visual proof to `README.md`.

## P2 — Medium Priority
4. **Live ML Inference in Investigation**: Wire `InvestigationEngine` to optionally read `models/xgboost_classifier.joblib` when present, rather than relying solely on deterministic rules.
