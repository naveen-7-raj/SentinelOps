# SentinelOps v0.3.0 — Multi-Service Autonomous AI Incident Investigator

**Tag**: `v0.3.0`  
**Repository**: https://github.com/naveen-7-raj/SentinelOps  
**License**: MIT (`LICENSE`)

---

## What's New in v0.3.0
- **Multi-Service Topology (`src/simulation/service_topology.py`)**: Configurable 6-service DAG (`api_gateway`, `auth_service`, `user_service`, `payment_service`, `database_service`, `notification_service`) with cycle detection.
- **Fault Propagation Simulator (`src/simulation/multi_service_simulator.py`)**: Deterministic, vectorized telemetry with hop-delayed cascading failures across 4 scenarios (`db_connection_exhaustion`, `payment_latency_degradation`, `auth_service_failure`, `notification_queue_backlog`).
- **Cross-Service ML (`src/models/multi_service_features.py`, `train_multi_service.py`)**: 17 causal features with chronological 70/15/15 split and train-only preprocessing (`models/multi_service/`).
- **Multi-Service Investigator (`src/agent/multi_service_investigator.py`)**: Dependency-aware root-cause ranking using temporal precedence, dependency direction, and optional ML predictions.
- **FastAPI & Streamlit (`src/api/routes/multi_service.py`, `src/dashboard/components/multi_service_view.py`)**: `/api/multi-service/{topology,health,telemetry,investigate}` and a new **Multi-Service** dashboard tab.
- **Verification**: `pip check` clean; `pytest -q` → **68 passed, 0 failed, 0 skipped**.

## Known Limitations
- Synthetic telemetry; simulated human-approved remediation only (no OS commands); local single-user scope (no API auth/TLS).
