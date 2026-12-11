"""Unit tests for the SentinelOps autonomous incident investigation agent."""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import pytest
from pydantic import ValidationError

from src.agent.investigation_engine import InvestigationEngine
from src.agent.remediation_planner import update_approval_status
from src.agent.schemas import Incident, RemediationRecommendation
from src.agent.tools import get_incident_timeline, get_metric_statistics


def _sample_telemetry() -> pd.DataFrame:
    timestamps = pd.date_range("2026-01-01 10:00:00", periods=10, freq="1min")
    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "cpu_usage": [30, 35, 40, 55, 70, 85, 92, 95, 94, 91],
            "memory_usage": [45, 46, 46, 47, 48, 48, 49, 49, 50, 50],
            "api_latency_ms": [40, 45, 50, 80, 120, 220, 350, 420, 400, 380],
            "error_rate": [0.2, 0.2, 0.3, 0.5, 1.0, 2.0, 6.0, 7.5, 6.5, 5.5],
            "db_connections": [60, 65, 70, 90, 120, 200, 360, 410, 405, 390],
            "request_rate": [150, 155, 160, 170, 180, 190, 200, 210, 205, 195],
            "disk_usage": [52.0] * 10,
            "network_io": [35.0] * 10,
        }
    )


def test_schema_validation_rejects_invalid_confidence_and_severity() -> None:
    with pytest.raises(ValidationError):
        Incident(
            incident_id="INC-1",
            timestamp=datetime(2026, 1, 1, 10, 9),
            severity="extreme",  # type: ignore[arg-type]
            detected_anomaly=True,
        )
    with pytest.raises(ValidationError):
        Incident(
            incident_id="INC-1",
            timestamp=datetime(2026, 1, 1, 10, 9),
            severity="high",
            detected_anomaly=True,
            detection_confidence=1.5,
        )


def test_remediation_requires_human_approval() -> None:
    with pytest.raises(ValidationError):
        RemediationRecommendation(
            action_id="ACT-1",
            action="Inspect logs",
            reason="High error rate",
            expected_effect="Find root cause",
            risk_level="low",
            requires_human_approval=False,
        )


def test_invalid_metric_name_raises() -> None:
    df = _sample_telemetry()
    with pytest.raises(ValueError, match="Invalid metric"):
        get_metric_statistics(df, "non_existent_metric", datetime(2026, 1, 1, 10, 9))


def test_missing_telemetry_returns_insufficient_evidence() -> None:
    engine = InvestigationEngine(window_minutes=30)
    inc = Incident(
        incident_id="INC-EMPTY",
        timestamp=datetime(2026, 1, 1, 10, 9),
        severity="high",
        detected_anomaly=True,
        affected_metrics=["cpu_usage"],
    )
    report = engine.investigate(inc, pd.DataFrame())
    assert report.investigation_status == "insufficient_evidence"
    assert report.confidence == 0.0
    assert report.recommended_actions == []


def test_timeline_chronological_and_deterministic_investigation() -> None:
    df = _sample_telemetry()
    inc = Incident(
        incident_id="INC-001",
        timestamp=datetime(2026, 1, 1, 10, 9),
        severity="high",
        detected_anomaly=True,
        affected_metrics=["cpu_usage", "db_connections", "api_latency_ms", "error_rate"],
    )
    engine = InvestigationEngine(window_minutes=30)
    r1 = engine.investigate(inc, df)
    r2 = engine.investigate(inc, df)

    assert r1 == r2
    assert r1.investigation_status == "completed"
    assert len(r1.root_cause_hypotheses) >= 2
    assert all(0.0 <= h.confidence <= 1.0 for h in r1.root_cause_hypotheses)
    assert all(a.requires_human_approval and a.approval_status == "pending" for a in r1.recommended_actions)

    timeline = get_incident_timeline(df, ["cpu_usage"], datetime(2026, 1, 1, 10, 9))
    timestamps = [t["timestamp"] for t in timeline]
    assert timestamps == sorted(timestamps)

    approved = update_approval_status(r1.recommended_actions[0], "approved")
    assert approved.approval_status == "approved"


def test_cascading_failure_and_ml_signal_alignment() -> None:
    df = _sample_telemetry()
    inc = Incident(
        incident_id="INC-CASCADE-01",
        timestamp=datetime(2026, 1, 1, 10, 9),
        severity="critical",
        detected_anomaly=True,
        affected_metrics=["cpu_usage", "db_connections", "api_latency_ms", "error_rate"],
        predicted_incident_type="db_connection_exhaustion",
        detection_confidence=0.92,
    )
    report = InvestigationEngine(window_minutes=30).investigate(inc, df)
    assert report.investigation_status == "completed"
    db_hyp = next(h for h in report.root_cause_hypotheses if h.cause == "Database Connection Pool Exhaustion")
    assert any("Cascading impact" in ev for ev in db_hyp.supporting_evidence)
    assert any("ML classifier predicted" in ev for ev in db_hyp.supporting_evidence)
