# SentinelOps v0.1.0 — Autonomous AI Incident Investigator

**Tag**: `v0.1.0`  
**Repository**: https://github.com/naveen-7-raj/SentinelOps  
**License**: MIT (`LICENSE`)

---

## Overview
SentinelOps is a CPU-friendly, local-first AI incident investigation platform that simulates infrastructure telemetry, detects anomalies and incident types using ML, investigates incidents with a deterministic evidence-based agent, and enforces human-in-the-loop approval for all simulated remediations.

## Core Capabilities
- **Telemetry Simulation & Causal Preprocessing**: 5,500 1-minute rows with diurnal patterns, AR(1) noise, 5 fault scenarios, chronological 70/15/15 splitting, and 18 features (`src/simulation/`, `src/preprocessing/`).
- **CPU-Friendly ML**: Isolation Forest (unsupervised), Random Forest (`class_weight="balanced"`), and XGBoost (`tree_method="hist"`), with XGBoost selected at **0.3922 validation Macro F1** on the simulated-data validation split (`src/models/`).
- **Deterministic Investigation Agent**: 6 read-only tools, supporting/contradicting evidence, `insufficient_evidence` fallback, and mandatory `requires_human_approval=True` (`src/agent/`).
- **FastAPI + SQLite + Streamlit**: REST API (`/api/health*`, `/metrics`, `/api/telemetry`, `/api/incidents`, `/api/investigations`, `/api/remediation`), `X-Request-ID` correlation logging, and dark-themed Streamlit UI (`src/api/`, `src/database/`, `src/dashboard/`).

## Verification Evidence
- **Local Windows Runtime (Python 3.12.8, `.venv312`)**: **44 passed, 0 failed** (`pytest -v`), live FastAPI & Streamlit (`HTTP 200`), live `CPU Resource Saturation` investigation, and SQLite remediation approval persistence.
- **GitHub Actions CI**: Configured for Python 3.12 (`Unit & Integration Tests` + `Data Pipeline & Model Training Smoke Run`).

## Known Limitations
- Evaluated on **simulated** single-service telemetry; metrics do not represent production generalization.
- Remediation actions are **simulated** (SQLite state only; no OS commands executed).
- Designed for local single-user deployment (no API authentication, TLS, or rate-limiting).
- Automated browser screenshots were not captured (`demo/screenshots/` is empty).
