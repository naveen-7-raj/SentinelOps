# SentinelOps — Day 2 Feature Engineering & Dataset Preparation Report

**Date**: 2026-12-09  
**Phase**: Day 2 — Phase 2 (Feature Engineering & Dataset Preparation)  
**Status**: Implementation Complete (Local Execution Pending)

---

## 1. Environment & Execution Status

- `python --version`, `py --version`, and `py -0p` all failed in this sandbox with `The file cannot be accessed by the system`.
- Per project rules, no software was installed automatically and no fake datasets were created.
- **Local Windows PowerShell Setup**:
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  pip install -r requirements.txt
  python -m src.simulation.incident_simulator
  python -m src.preprocessing.data_processor
  python -m src.preprocessing.feature_engineering
  pytest
  ```

## 2. Features Created (`window = 10` minutes)

In addition to the 8 raw numeric telemetry features, `src/preprocessing/feature_engineering.py` creates 10 causal temporal features:
- `cpu_usage_rolling_mean`, `cpu_usage_rolling_std`
- `memory_usage_rolling_mean`, `memory_usage_change`
- `api_latency_rolling_mean`, `api_latency_change`
- `error_rate_rolling_mean`
- `db_connections_rolling_mean`, `db_connections_change`
- `request_rate_rolling_mean`

## 3. Features Excluded

- `timestamp` (raw time identifier)
- `incident_type` (multi-class target label)
- `is_anomaly` (binary target label)

## 4. Leakage Prevention Checks

- **Causal Rolling**: All rolling means/stds and `.diff()` calculations use past and current observations only.
- **Split-First Isolation**: Chronological splitting (`70%` train / `15%` validation / `15%` test) is performed **before** rolling feature computation so no rolling window crosses split boundaries.
- **Boundary Alignment**: `_find_safe_split_index()` aligns split points to `normal` gaps so incident events do not straddle splits.

## 5. Known Limitations

- `train.csv`, `validation.csv`, `test.csv`, `feature_columns.json`, and `preprocessing_config.json` have not been generated in this environment due to the `python.exe` access restriction.
