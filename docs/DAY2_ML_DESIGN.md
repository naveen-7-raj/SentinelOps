# SentinelOps — Day 2 ML Design & Readiness Audit

**Date**: 2026-12-09  
**Phase**: Day 2 — Phase 1 (ML Readiness Audit)  
**Status**: Design Complete (Local Execution Pending)

---

## 1. Day 1 Verification & Environment Status

- **Codebase & Structure**: All Day 1 modules (`src/simulation/incident_simulator.py`, `src/preprocessing/data_processor.py`, `src/visualization/exploratory_analysis.py`), tests (`tests/test_incident_simulator.py`, `tests/test_data_processor.py`), and reports (`reports/DAY1_FINAL_REPORT.md`) are present.
- **Execution Check**: Running `python -m src.simulation.incident_simulator` in the current shell failed with:
  `Program 'python.exe' failed to run: The file cannot be accessed by the system`
  Consequently, `data/raw/system_telemetry.csv`, `data/processed/telemetry_dataset.csv`, `data/raw/incident_metadata.csv`, and `pytest` outputs have not been generated in this environment yet.

---

## 2. Dataset Audit (Schema & Contract)

Based on `src/simulation/incident_simulator.py` and `src/preprocessing/data_processor.py`:

- **Configured Record Count**: `5,500` rows at `1min` intervals (`2026-01-01 00:00:00` onward, ~3.82 days).
- **Total Columns**: `11` (`8` numeric features, `1` timestamp, `2` label columns).
- **Columns & Types**:
  - `timestamp` (`datetime64[ns]`): Strictly monotonic, deduplicated.
  - `cpu_usage` (`float64`, `[0.0, 100.0]` %)
  - `memory_usage` (`float64`, `[0.0, 100.0]` %)
  - `api_latency_ms` (`float64`, `[1.0, 10000.0]` ms)
  - `error_rate` (`float64`, `[0.0, 100.0]` %)
  - `db_connections` (`int64`, `[0, 500]` count)
  - `request_rate` (`float64`, `[0.0, 5000.0]` req/s)
  - `disk_usage` (`float64`, `[0.0, 100.0]` %)
  - `network_io` (`float64`, `[0.0, 2000.0]` MB/s)
  - `incident_type` (`str`): `normal`, `cpu_spike`, `memory_leak`, `db_connection_exhaustion`, `api_latency_degradation`, `error_rate_spike`.
  - `is_anomaly` (`int64`): `0` (`normal`) or `1` (any incident).
- **Missing Values & Duplicates**: Enforced to `0` by `validate_processed_telemetry()`.

---

## 3. Data Leakage Audit

### Excluded Features
- **`incident_type`** and **`is_anomaly`**: Target labels; must never be included in `X`.
- **`timestamp`**: Raw timestamp identifier; excluded from model features so models cannot memorize absolute time windows.

### Leakage Risks & Mitigations
1. **Scaler / Imputer Leakage**: `StandardScaler` or any rolling statistics must be fit **only** on `X_train` and transformed onto `X_val` and `X_test`.
2. **Temporal Window Leakage**: Random row-level splitting would place adjacent 1-minute rows from the same incident into both train and test sets, inflating metrics.
3. **Deterministic Label Mapping**: `is_anomaly` is deterministically derived from `incident_type != "normal"`. Neither may be used to predict the other.

---

## 4. Temporal Splitting Strategy

- **Method**: Chronological, non-shuffled split:
  - **Train**: First `70%` of timeline (~3,850 rows)
  - **Validation**: Next `15%` of timeline (~825 rows)
  - **Test**: Final `15%` of timeline (~825 rows)
- **Boundary Alignment**: Split indices will be adjusted to the nearest `normal` gap if a scheduled incident window straddles a 70%/85% boundary, preventing the same incident event from appearing in two splits.
- **Isolation**: Validation and test sets remain completely unseen during training and hyperparameter tuning.

---

## 5. Model Plan

### 1. Isolation Forest (Unsupervised Anomaly Detection)
- **Inputs**: `8` numeric telemetry features (`FEATURE_COLUMNS`), scaled with `StandardScaler` fit on `X_train`.
- **Training**: Fit on `X_train` **without** `is_anomaly` or `incident_type` labels.
- **Output**: Binary anomaly prediction (`1` = anomaly, `0` = normal) and continuous anomaly score.

### 2. Random Forest (Supervised Incident Classification)
- **Inputs**: `8` numeric telemetry features (`FEATURE_COLUMNS`).
- **Training**: Fit on `(X_train, y_train)` where `y_train` is encoded `incident_type`.
- **Output**: Multi-class `incident_type` prediction + class probabilities.

### 3. XGBoost (Supervised Incident Classification)
- **Inputs**: `8` numeric telemetry features (`FEATURE_COLUMNS`).
- **Training**: Fit on `(X_train, y_train)` using CPU-friendly histogram tree method (`tree_method="hist"`, `n_jobs=-1`).
- **Output**: Multi-class `incident_type` prediction + class probabilities.
- *Note*: `xgboost` is not yet in `requirements.txt` and should be added in Phase 2.

---

## 6. Evaluation Metrics

- **Unsupervised (Isolation Forest vs. `is_anomaly`)**: Precision, Recall, F1-score, ROC-AUC, PR-AUC.
- **Supervised (Random Forest & XGBoost vs. `incident_type`)**: Macro-F1, Weighted-F1, per-class Precision/Recall, Confusion Matrix.

---

## 7. Known Limitations

- `xgboost` is not yet installed/listed in `requirements.txt`.
- Class imbalance: `normal` dominates (~85–90% of rows), requiring `class_weight="balanced"` (Random Forest) or sample weighting and Macro-F1 evaluation.
- Local Python execution is required to generate the datasets and verify runtime splits.
