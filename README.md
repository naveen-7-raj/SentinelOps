# SENTINELOPS

[![SentinelOps CI](https://github.com/naveen-7-raj/SentinelOps/actions/workflows/ci.yml/badge.svg)](https://github.com/naveen-7-raj/SentinelOps/actions/workflows/ci.yml)

**Autonomous AI Incident Investigation Platform** — CPU-friendly infrastructure telemetry simulation, ML anomaly detection, deterministic evidence-based root-cause analysis, and human-approved simulated remediation.

> **Documentation**: [Architecture](docs/SENTINELOPS_ARCHITECTURE.md) | [Engineering Decisions](docs/ENGINEERING_DECISIONS.md) | [ML Overview](docs/ML_ENGINEERING_OVERVIEW.md) | [API Docs](docs/API_DOCUMENTATION.md) | [Observability](docs/OBSERVABILITY_AND_MONITORING.md) | [Demo Guide](docs/DEMO_GUIDE.md) | [Local Windows Setup](docs/LOCAL_WINDOWS_SETUP.md) | [Interview Prep](docs/TECHNICAL_INTERVIEW_PREPARATION.md) | [5-Min Presentation](docs/5_MINUTE_PROJECT_PRESENTATION.md)

---

## Problem & Value

Distributed infrastructure generates noisy multi-metric telemetry. During incidents, engineers manually correlate CPU, memory, latency, error rates, and database connections under time pressure. **SentinelOps** automates evidence collection and hypothesis ranking while enforcing a **human-in-the-loop (HITL)** approval gate before any simulated remediation.

## Architecture

```mermaid
flowchart LR
    Sim["Simulation Engine<br/>(src/simulation/)"] --> Prep["Preprocessing & Features<br/>(src/preprocessing/)"]
    Prep --> ML["ML Models<br/>(Isolation Forest, RF, XGBoost)"]
    Prep --> Agent["Investigation Engine<br/>(src/agent/)"]
    Agent --> DB["SQLite Persistence<br/>(src/database/)"]
    API["FastAPI Backend<br/>(src/api/)"] --> Agent
    API --> DB
    API --> UI["Streamlit Dashboard<br/>(src/dashboard/)"]
```

## Key Implemented Capabilities

- **Telemetry Simulation & Causal Preprocessing**: 5,500+ 1-minute rows with diurnal cycles, AR(1) noise, 5 fault scenarios, chronological 70/15/15 splitting, and 10 causal rolling/diff features (`src/simulation/`, `src/preprocessing/`).
- **CPU-Friendly ML**: Unsupervised Isolation Forest, Random Forest (`class_weight="balanced"`), and XGBoost (`tree_method="hist"`), selected by validation Macro F1 (`random_forest`: `0.6645` Val / `0.7103` Test Macro F1), with live `POST /api/predict` inference and per-prediction feature importance (`src/models/`, `src/api/routes/predict.py`).
- **Deterministic Investigation Agent**: 6 read-only tools, cascading failure detection, ML prediction alignment, supporting/contradicting evidence, `insufficient_evidence` fallback, and mandatory `requires_human_approval=True` (`src/agent/`).
- **FastAPI + SQLite**: REST API (`/api/health*`, `/metrics`, `/api/predict`, `/api/telemetry`, `/api/incidents`, `/api/investigations`, `/api/remediation`) with `X-Request-ID` correlation logging and `50` passing `pytest` tests (`src/api/`, `src/database/`, `src/utils/`).
- **Streamlit Dashboard**: Dark-themed AIOps UI with interactive **Create Simulated Incident** form (`src/dashboard/`).

## Dashboard Screenshots

### Overview & System Health
![SentinelOps Overview](docs/screenshots/sentinelops_overview.png)

### Infrastructure Telemetry
![SentinelOps Telemetry](docs/screenshots/sentinelops_telemetry.png)

### Incident Management
![SentinelOps Incidents](docs/screenshots/sentinelops_incidents.png)

### AI Incident Investigation
![SentinelOps Investigation](docs/screenshots/sentinelops_investigation.png)

### Human-in-the-Loop Remediation Approval
![SentinelOps Remediation](docs/screenshots/sentinelops_remediation.png)

## Quick Start (Windows PowerShell, Python 3.12)

> **Note**: CI is verified on **Python 3.12** (`ubuntu-latest`). Local Windows execution requires installing **Python 3.12** (https://www.python.org/downloads/release/python-3128/).

```powershell
.\scripts\setup_windows.ps1
.\.venv312\Scripts\Activate.ps1
python -m src.simulation.incident_simulator
python -m src.preprocessing.data_processor
python -m src.preprocessing.feature_engineering
python -m src.models.train_models
pytest -v
```
Launch Backend: `.\scripts\run_backend.ps1` | Launch Dashboard: `.\scripts\run_dashboard.ps1`

## Honest Limitations

- **Simulated Remediation Only**: Approving/rejecting actions updates SQLite `approval_status` only; no OS commands are executed.
- **Local Single-User Scope**: No built-in API authentication, TLS, or rate-limiting.
- **Synthetic Telemetry**: Non-overlapping single-service fault windows.

## License

This project is licensed under the [MIT License](LICENSE).
