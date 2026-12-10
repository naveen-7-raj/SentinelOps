# Synthetic Data Generation Assumptions

This document outlines the modeling assumptions used in `src/simulation/incident_simulator.py` to generate `data/raw/system_telemetry.csv` and `data/raw/incident_metadata.csv`.

## 1. Time Resolution & Horizon
- **Sampling Interval**: 1-minute intervals (`freq="1min"`).
- **Dataset Size**: Default 5,500 records (~3.82 days), exceeding the 5,000-record minimum while remaining lightweight for CPU-only processing.

## 2. Baseline (Normal) Operation
- **Diurnal Traffic Pattern**: System load (`request_rate`, `cpu_usage`, `db_connections`, `network_io`, `api_latency_ms`) follows a 24-hour sinusoidal cycle reflecting daytime peak traffic and nighttime troughs.
- **Temporal Autocorrelation**: Noise is modeled as an AR(1) process (`phi=0.7`) rather than pure i.i.d. white noise, ensuring consecutive timestamps exhibit realistic short-term inertia.
- **Disk Usage**: Modeled with a slow upward linear drift (+2.5% over the horizon) plus minor noise, representing gradual log/data accumulation.

## 3. Incident Dynamics
- **Smooth Envelope**: Incidents (except memory leaks) follow a 3-phase envelope: 25% ramp-up, 50% sustained peak, and 25% recovery.
- **Memory Leak**: Modeled as a steady linear climb followed by a sharp drop (last 10% of the window) representing a service restart.
- **Cross-Metric Coupling**:
  - `cpu_spike` elevates `api_latency_ms` due to compute contention.
  - `db_connection_exhaustion` saturates `db_connections`, spikes `api_latency_ms`, and increases `error_rate` from timeouts.
  - `api_latency_degradation` increases `api_latency_ms` and mildly elevates `db_connections` and `error_rate`.
  - `error_rate_spike` increases `error_rate` and slightly reduces `request_rate`.

## 4. Physical Bounds & Data Integrity
- All metrics are clamped to physically valid ranges (e.g., percentages in `[0, 100]`, `db_connections` in `[0, 500]`, `api_latency_ms >= 1.0`).
- No future data is used in generating past rows (zero data leakage), and timestamps are strictly monotonic.
