# SentinelOps v0.3.0 — Implementation Plan

1. **Foundation (Completed)**: `src/simulation/service_topology.py` + `tests/test_service_topology.py`.
2. **Multi-Service Simulator (Completed)**: `src/simulation/multi_service_simulator.py` + `tests/test_multi_service_simulator.py` (6 services, 4 fault scenarios, hop-based propagation delays).
3. **ML Migration**: Add service-aware & cross-service correlation features while keeping chronological 70/15/15 split and `RandomForest` baseline.
4. **Database & API**: Add optional `service_name` / `affected_services` fields backward-compatibly.
5. **Dashboard**: Add service health & dependency view to existing 5-page dark Streamlit UI.
