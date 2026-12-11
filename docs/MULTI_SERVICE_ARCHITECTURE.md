# SentinelOps v0.3.0 — Multi-Service Architecture

> **Status**: Architecture & Foundation Phase (`ServiceTopology` implemented; full multi-service simulator, ML retraining, and dashboard views planned).

## 1. Existing v0.2.0 Baseline
- `incident_simulator.py` generates single-service telemetry (`5,500` rows, 10 incident windows).
- `train_models.py` trains Isolation Forest, Random Forest (`0.6645` Val / `0.7103` Test Macro F1), and XGBoost.
- FastAPI + SQLite + Streamlit operate on single-service incidents.

## 2. Target Multi-Service Topology (`src/simulation/service_topology.py`)

```mermaid
flowchart LR
    GW["api_gateway"] --> AUTH["auth_service"]
    GW --> PAY["payment_service"]
    AUTH --> USER["user_service"]
    USER --> DB["database_service"]
    USER --> NOTIF["notification_service"]
    PAY --> DB
```
