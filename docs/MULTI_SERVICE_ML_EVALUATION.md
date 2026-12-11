# SentinelOps v0.3.0 — Multi-Service ML Evaluation (Experimental)

Implemented in `src/models/train_multi_service.py`:
- **Chronological 70/15/15 Split**: Split by unique timestamps before computing rolling features.
- **Train-Only Preprocessing**: `SimpleImputer(strategy="median")`, `StandardScaler`, and `LabelEncoder` fit on `train` only.
- **Artifacts**: Saved separately under `models/multi_service/` (`multi_service_classifier.joblib`, `multi_service_metadata.json`), leaving v0.2.0 `models/` untouched.
