# SentinelOps — System Architecture

## 1. High-Level Architecture

```mermaid
flowchart LR
    Sim["Simulation Engine<br/>(src/simulation/)"] --> Prep["Preprocessing & Feature Eng.<br/>(src/preprocessing/)"]
    Prep --> ML["ML Models<br/>(Isolation Forest, RF, XGBoost)"]
    Prep --> Agent["Investigation Engine<br/>(src/agent/)"]
    Agent --> DB["SQLite Persistence<br/>(src/database/)"]
    API["FastAPI Backend<br/>(src/api/)"] --> Agent
    API --> DB
    API --> UI["Streamlit Dashboard<br/>(src/dashboard/)"]
```

## 2. Component Responsibilities
- **Simulation (`src/simulation/incident_simulator.py`)**: Generates 5,500+ 1-minute synthetic telemetry rows with diurnal cycles, AR(1) noise, and 5 fault scenarios.
- **Preprocessing (`src/preprocessing/`)**: Validates schema/bounds, sorts chronologically, and computes 10 causal rolling/diff features independently per 70/15/15 split.
- **ML (`src/models/`)**: Trains Isolation Forest (unsupervised), Random Forest (`class_weight="balanced"`), and XGBoost (`tree_method="hist"`), selecting the best supervised model by validation Macro F1.
- **Investigation Agent (`src/agent/`)**: Collects evidence via 6 read-only tools, ranks candidate root-cause hypotheses with supporting/contradicting evidence, and plans human-approved recommendations.
- **Backend & DB (`src/api/`, `src/database/`)**: FastAPI REST API backed by SQLite (`data/sentinelops.db`) via SQLAlchemy 2.0 ORM.
- **Dashboard (`src/dashboard/`)**: Dark-themed Streamlit UI (`Overview`, `Telemetry`, `Incidents`, `Investigation`, `Remediation`).
