# SentinelOps v0.3.0 — Multi-Service Investigation Engine

Implemented in `src/agent/multi_service_investigator.py` (`MultiServiceInvestigator`):
- Inspects a focused `[incident_time - window_minutes, incident_time]` window across all services.
- Identifies abnormal services via deterministic telemetry thresholds (`error_rate`, `api_latency_ms`, `db_connections`, `queue_depth`).
- Optionally loads `models/multi_service/multi_service_classifier.joblib` as supporting evidence (gracefully skipped if missing).
- Returns `MultiServiceInvestigationResult` with `primary_root_cause_service`, `affected_services`, `cascading_failure_detected`, `propagation_chain`, `candidate_root_causes`, `supporting_evidence`, `contradicting_evidence`, and `insufficient_evidence`.
