# SentinelOps v0.3.0 — Root-Cause Reasoning Design

Each abnormal service is scored heuristically in `[0.05, 0.95]`:
1. **Base Score**: `0.40`.
2. **Temporal Precedence**: `+0.30` if the service is the earliest abnormal service in the window.
3. **Dependency Direction**: `+0.25` if it has no abnormal downstream dependencies (root/leaf candidate); `-0.15` if a downstream dependency is already abnormal (likely cascading symptom).
4. **Insufficient Evidence**: Returns `insufficient_evidence=True` and `investigation_confidence=0.0` when telemetry is empty or all services are normal.
