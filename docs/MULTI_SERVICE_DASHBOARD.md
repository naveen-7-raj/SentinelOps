# SentinelOps v0.3.0 — Multi-Service Dashboard

Implemented in `src/dashboard/components/multi_service_view.py` under the **Multi-Service** sidebar tab:
- **6 Service Health Cards**: Displays `normal`/`degraded`/`critical` status, latency, error rate, and CPU.
- **Service Dependency Topology**: Lists each service and its downstream dependencies from `GET /api/multi-service/topology`.
- **Cross-Service Telemetry**: Interactive service and metric selectors plotting `GET /api/multi-service/telemetry`.
- **Multi-Service Investigation**: Triggers `POST /api/multi-service/investigate` and displays `primary_root_cause_service`, `propagation_chain`, and candidate heuristic scores.
