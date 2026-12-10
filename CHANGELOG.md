# Changelog

## [0.1.0-rc1] — Unreleased
### Implemented
- Synthetic infrastructure telemetry simulator (`src/simulation/incident_simulator.py`) with 5 fault scenarios.
- Chronological data preprocessing and causal feature engineering (`src/preprocessing/`).
- CPU-friendly ML pipeline: Isolation Forest, Random Forest, and XGBoost (`src/models/`).
- Deterministic AI investigation agent with supporting/contradicting evidence and HITL remediation (`src/agent/`).
- FastAPI backend + SQLite persistence (`src/api/`, `src/database/`) and Streamlit dashboard (`src/dashboard/`).
- Centralized configuration, structured logging, and GitHub Actions Python 3.12 CI (`.github/workflows/ci.yml`).

### Proposed (Not Yet Implemented)
- Simultaneous overlapping multi-service cascading incident scenarios.
- Optional local LLM summarization layer.
