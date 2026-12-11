# SentinelOps v0.3.0 — Multi-Service Feature Engineering

Implemented in `src/models/multi_service_features.py` (`17` causal features):
- **8 Raw Metrics**: `cpu_utilization`, `memory_utilization`, `api_latency_ms`, `error_rate`, `request_throughput`, `db_connections`, `queue_depth`, `network_latency_ms`.
- **6 Service-Level Causal Features**: `cpu_rolling_mean`, `latency_rolling_mean`, `error_rate_rolling_mean`, `latency_diff`, `queue_depth_diff`, `db_connections_diff`.
- **3 Cross-Service Dependency Features**: `downstream_max_latency_ms`, `downstream_max_error_rate`, `upstream_avg_latency_ms` (computed at the same timestamp `t` via `ServiceTopology`, zero future leakage).
- **Excluded**: `timestamp`, `service_name`, `incident_type`, `is_anomaly`, `root_cause_service`.
