# SentinelOps — Remediation Safety Controls

- **Mandatory Human Approval**: `RemediationRecommendation` enforces `requires_human_approval=True`.
- **Simulated Only**: Approving or rejecting an action only updates `approval_status` in SQLite (`data/sentinelops.db`). No OS commands, process kills, or service restarts are executed.
- **State Machine Guard**: `repository.update_remediation_decision()` blocks duplicate transitions (`approved -> approved`, `rejected -> rejected`) and reversals (`approved <-> rejected`).
