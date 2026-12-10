# SentinelOps — Investigation Traceability

Every `InvestigationReport` (`src/agent/schemas.py`) records:
1. `incident_id` and `summary`
2. `timeline` (chronological metric snapshots)
3. `collected_evidence` (tool source, observation, timestamp, relevance, related metric)
4. `root_cause_hypotheses` (candidate cause, explanation, `supporting_evidence`, `contradicting_evidence`, `confidence`, `alternative_causes`)
5. `recommended_actions` (action, reason, expected_effect, risk_level, `requires_human_approval=True`, `approval_status`)
6. `investigation_status` (`completed` or `insufficient_evidence`)
