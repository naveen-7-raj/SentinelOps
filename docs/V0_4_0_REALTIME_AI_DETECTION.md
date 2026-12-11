# SentinelOps v0.4.0 — Real-Time AI & Statistical Detection

## 1. Model Compatibility Assessment
- Existing `IsolationForest`, `RandomForest`, and `XGBoost` models require **18 infrastructure features** (`cpu_usage`, `memory_usage`, `disk_usage`, `network_io`, `db_connections`, etc.).
- Live HTTP telemetry from `sample-service` genuinely measures **4 signals** (`sample_requests_total`, `sample_errors_total`, `sample_request_latency_seconds`, `up`).
- To avoid fabricating missing features, `check_ml_model_compatibility()` honestly reports `ml_compatible: false` and activates **statistical rolling-baseline detection** (`statistical_anomaly_detection`).

## 2. Detection Logic & API
- **Feature Extraction (`src/detection/live_features.py`):** Computes delta request/error rates, average latency (ms), rolling baseline mean/std, z-score, and staleness from `LiveTelemetryRecord`.
- **Detector (`src/detection/realtime_detector.py`):** Requires `min_observations >= 3`, flags `http_error_spike` or `latency_spike`, deduplicates open `INC-LIVE-*` incidents, and resolves them upon recovery.
- **API Routes (`/api/detection/*`):** `health`, `status`, `latest`, `anomalies`, `statistics`, and `evaluate`.
