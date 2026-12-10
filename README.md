# SENTINELOPS

[![SentinelOps CI](https://github.com/naveen-7-raj/SentinelOps/actions/workflows/ci.yml/badge.svg)](https://github.com/naveen-7-raj/SentinelOps/actions/workflows/ci.yml)

**Autonomous AI Incident Investigation Platform**

> **Documentation**: [Architecture](docs/SENTINELOPS_ARCHITECTURE.md) | [Demo Guide](docs/DEMO_GUIDE.md) | [Local Windows Setup](docs/LOCAL_WINDOWS_SETUP.md) | [Interview Prep](docs/TECHNICAL_INTERVIEW_PREPARATION.md) | [5-Min Presentation](docs/5_MINUTE_PROJECT_PRESENTATION.md)

---

## Problem Statement

Modern software infrastructure generates vast volumes of telemetry—CPU utilization, memory pressure, disk I/O, network latency, and error rates—across distributed services. When anomalies occur, Site Reliability Engineers (SREs) and DevOps teams must manually correlate metrics, inspect logs, and diagnose root causes under high time pressure. This manual triage is slow, error-prone, and leads to prolonged Mean Time to Resolution (MTTR) and alert fatigue.

## Project Objectives

SentinelOps is an intelligent, CPU-friendly incident investigation platform designed to:

1. **Simulate Realistic Infrastructure Telemetry**: Generate synthetic multi-service time-series metrics with injected fault scenarios (e.g., memory leaks, CPU spikes, network saturation, cascading failures).
2. **Detect Anomalies Using Machine Learning**: Apply lightweight, interpretable ML models to identify abnormal system behavior in real time without requiring GPU acceleration.
3. **Investigate Incidents Autonomously**: Use an AI investigation agent to correlate anomalous metrics, trace potential root causes, and synthesize structured incident reports.
4. **Recommend Corrective Actions with Human Approval**: Propose actionable remediation steps while enforcing a human-in-the-loop (HITL) approval gate before any corrective action is executed.

## Proposed Architecture

SentinelOps follows a modular, layered architecture:

1. **Simulation Layer (`src/simulation/`)**: Produces realistic baseline infrastructure telemetry and injects controlled incident scenarios.
2. **Data Engineering & Preprocessing Layer (`src/preprocessing/`)**: Cleans, normalizes, and engineers rolling statistical features from raw telemetry data.
3. **Anomaly Detection Layer *(Planned - Phase 2/3)***: Evaluates engineered features using CPU-efficient ML models (e.g., Isolation Forest, statistical baselines).
4. **AI Investigation & Remediation Layer *(Planned - Phase 4)***: Correlates detected anomalies, performs root-cause reasoning, and generates human-approved remediation recommendations.
5. **Visualization & Reporting Layer (`src/visualization/`, `reports/`)**: Generates diagnostic plots, incident timelines, and summary reports.

## Technology Stack

- **Language**: Python 3.10+
- **Data Engineering**: `numpy`, `pandas`, `scikit-learn`
- **Visualization**: `matplotlib`, `seaborn`
- **Configuration & Environment**: `pyyaml`, `python-dotenv`
- **Testing & Quality**: `pytest`

All dependencies are free, open-source, and optimized for CPU-only execution.

## Five-Day Development Roadmap

| Day | Phase | Focus |
| --- | --- | --- |
| **Day 1** | **Architecture & Data Foundation** | Project structure, configuration, documentation, and Python packaging setup. |
| **Day 2** | **Simulation & Preprocessing** | Synthetic infrastructure telemetry generator, fault injection, and feature engineering pipeline. |
| **Day 3** | **Anomaly Detection (ML)** | CPU-friendly anomaly detection models, evaluation metrics, and model persistence. |
| **Day 4** | **AI Investigation Agent** | Autonomous incident correlation, root-cause analysis, and human-in-the-loop remediation recommendations. |
| **Day 5** | **Integration & Reporting** | End-to-end pipeline orchestration, diagnostic visualizations, and final documentation. |

## Hardware & Budget Constraints

- **Budget**: ₹0 (100% free and open-source; no paid APIs or subscriptions).
- **Operating System**: Windows
- **Hardware**: Samsung Galaxy Book4 (16 GB RAM, CPU-only, no dedicated GPU).
- **Design Principle**: Lightweight, memory-conscious, and CPU-friendly—no large model downloads or unnecessary dependencies.
