# Day 1 Exploratory Data Analysis Report

**Project**: SentinelOps — Autonomous AI Incident Investigation Platform  
**Source Script**: `src/visualization/exploratory_analysis.py`  
**Target Dataset**: `data/processed/telemetry_dataset.csv`

---

## 1. Dataset Composition

- **Sampling Frequency**: 1-minute intervals (`1min`), chronologically ordered.
- **Features**: 8 numeric infrastructure telemetry metrics (`cpu_usage`, `memory_usage`, `api_latency_ms`, `error_rate`, `db_connections`, `request_rate`, `disk_usage`, `network_io`).
- **Labels**: `incident_type` (6 categories: `normal`, `cpu_spike`, `memory_leak`, `db_connection_exhaustion`, `api_latency_degradation`, `error_rate_spike`) and binary `is_anomaly` (`0` = normal, `1` = incident).
- **Class Balance**: Predominantly normal operation with multiple distinct, non-overlapping incident windows distributed across the timeline.

## 2. Normal System Behaviour

- **Diurnal Seasonality**: `request_rate`, `cpu_usage`, `db_connections`, `network_io`, and `api_latency_ms` follow a 24-hour sinusoidal cycle reflecting daytime peak load and nighttime troughs.
- **Temporal Continuity**: Short-term variations are governed by AR(1) autocorrelated noise, avoiding unrealistic row-to-row jumps.
- **Disk Usage**: Exhibits a slow, steady upward drift representing gradual log and data accumulation.

## 3. Behaviour of Each Incident Category

1. **`cpu_spike`**: Rapid ramp-up of `cpu_usage` toward saturation (85–99%), accompanied by moderate `api_latency_ms` elevation due to compute contention.
2. **`memory_leak`**: Steady linear climb in `memory_usage` toward 90–98%, followed by a sharp drop back to baseline representing a service restart.
3. **`db_connection_exhaustion`**: Sharp rise in `db_connections` toward the pool limit (500), driving severe `api_latency_ms` spikes and elevated `error_rate` from connection timeouts.
4. **`api_latency_degradation`**: Pronounced `api_latency_ms` degradation with mild secondary increases in `db_connections` and `error_rate`.
5. **`error_rate_spike`**: Sudden surge in `error_rate` (HTTP 5xx failures) accompanied by a slight dip in `request_rate`.

## 4. Important Feature Relationships

- **Load Coupling**: `request_rate`, `cpu_usage`, `db_connections`, and `network_io` are positively correlated during normal diurnal cycles.
- **Contention Coupling**: During incidents, `db_connections` and `api_latency_ms` exhibit strong positive correlation, as do `api_latency_ms` and `error_rate`.
- **Independent Drift**: `disk_usage` is largely independent of short-term traffic and incident spikes.

## 5. Data Limitations

- **Synthetic Origin**: Metrics are generated from mathematical models rather than production hosts; real-world systems may exhibit noisier, multi-modal, or overlapping failure modes.
- **Single-Service Scope**: Telemetry represents a unified service view rather than a multi-node microservice topology.
- **Non-Overlapping Incidents**: Scheduled incidents do not overlap in time, whereas real incidents can cascade simultaneously.

## 6. Suitability for Initial Anomaly Detection Experiments

The dataset is **well-suited** for initial CPU-friendly anomaly detection experiments (e.g., Isolation Forest, rolling Z-score baselines):
- It preserves strict chronological ordering without data leakage.
- Incidents exhibit realistic temporal progression (ramp-up, peak, recovery) rather than isolated point outliers.
- Clear normal vs. incident separation exists across multiple correlated metrics.
