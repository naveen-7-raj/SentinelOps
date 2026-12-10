# SentinelOps — Investigation Agent Architecture

## 1. Overview

The SentinelOps investigation agent (`src/agent/`) is a deterministic, CPU-friendly, evidence-based incident investigation engine. It operates without mandatory LLM APIs and enforces human-in-the-loop (HITL) approval for all remediation recommendations.

## 2. Module Responsibilities

- **`schemas.py`**: Pydantic v2 data contracts (`Incident`, `Evidence`, `RootCauseHypothesis`, `RemediationRecommendation`, `InvestigationReport`) with strict bounds and approval validation.
- **`tools.py`**: Six read-only, deterministic investigation tools (`get_metric_history`, `get_metric_statistics`, `get_correlated_metrics`, `get_incident_timeline`, `get_recent_incidents`, `get_service_health`).
- **`evidence_collector.py`**: Coordinates tool calls to assemble structured `Evidence` items and chronological timelines.
- **`root_cause_analyzer.py`**: Evaluates multiple candidate hypotheses, recording both supporting and contradicting evidence with explainable confidence scores in `[0.05, 0.95]`.
- **`remediation_planner.py`**: Maps hypotheses to safe, read-only diagnostic recommendations with `requires_human_approval=True` and `approval_status="pending"`.
- **`investigation_engine.py`**: Orchestrates the end-to-end workflow and returns `insufficient_evidence` when telemetry is missing.

## 3. Safety Controls & Future LLM Integration

- **No OS Execution**: No shell commands, process kills, or service restarts are executed.
- **LLM Extensibility**: `InvestigationEngine.investigate()` is decoupled from any LLM framework, allowing a future local LLM or LangGraph node to consume `Evidence` and `RootCauseHypothesis` objects without changing tool interfaces.
