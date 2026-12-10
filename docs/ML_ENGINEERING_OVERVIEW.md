# SentinelOps — ML Engineering Overview

- **Data Generation (`src/simulation/incident_simulator.py`)**: 5,500 1-minute rows (`seed=42`) with diurnal seasonality, AR(1) noise, and 5 fault types (`cpu_spike`, `memory_leak`, `db_connection_exhaustion`, `api_latency_degradation`, `error_rate_spike`).
- **Leakage Prevention (`src/preprocessing/feature_engineering.py`)**: Chronological 70/15/15 split **before** causal rolling/diff feature computation; `timestamp`, `incident_type`, and `is_anomaly` excluded from `X`; `SimpleImputer` and `StandardScaler` fit on `X_train` only.
- **Model Selection (`src/models/train_models.py`)**: Isolation Forest fit on `X_train_scaled` without labels; Random Forest and XGBoost compared via **validation Macro F1**; test set evaluated only once after selection.
- **Limitations**: Synthetic single-service data with non-overlapping incidents; CI smoke-run metrics do not represent production generalization.
