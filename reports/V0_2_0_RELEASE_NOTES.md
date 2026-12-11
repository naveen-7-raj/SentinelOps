# SentinelOps v0.2.0 — Autonomous AI Incident Investigator

**Tag**: `v0.2.0`  
**Repository**: https://github.com/naveen-7-raj/SentinelOps  
**License**: MIT (`LICENSE`)

---

## What's New Since v0.1.0
- **Chronological Test-Set Coverage**: Updated `schedule_incidents()` so the final 15% chronological `test` split includes `cpu_spike` and `error_rate_spike` alongside `normal` (`random_forest` selected: `0.6645` Val Macro F1 / `0.7103` Test Macro F1, vs `dummy_most_frequent` `0.3063` Test Macro F1).
- **Live ML Inference (`POST /api/predict`)**: Connected trained `joblib` artifacts with `top_contributing_features` explainability and `uncalibrated_model_score` disclosure.
- **API & DB Hardening**: Added `SQLAlchemyError` rollback on all DB write paths, strict `incident_id`/`action_id` regex validation, `GET /api/incidents` pagination, and `mtime`-cached telemetry loading (`GET /api/health` mean `5.87ms`, `POST /api/predict` mean `88.96ms`).
- **Investigation Engine**: Added cascading failure detection and ML prediction alignment in `root_cause_analyzer.py`.
- **Streamlit UI/UX**: Dark cybersecurity theme, top status header, and interactive **Create Simulated Incident** form.
- **Automated Tests**: Expanded from `44` to **`50` passing `pytest` tests** (`0` failed, `0` skipped).
