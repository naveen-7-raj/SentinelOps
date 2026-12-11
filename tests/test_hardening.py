"""Product hardening tests for configuration, logging, and edge-case API safety."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.api.dependencies import get_telemetry_df
from src.api.main import app
from src.database.connection import create_db_engine, get_db, init_db
from src.utils.config import get_settings


@pytest.fixture()
def client(tmp_path: Path):
    db_file = tmp_path / "test_hardening.db"
    test_engine = create_db_engine(db_file)
    init_db(test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def test_settings_defaults() -> None:
    s = get_settings()
    assert s.app_name == "SentinelOps"
    assert s.api_port == 8000
    assert s.request_timeout == 5.0


def test_missing_incident_investigation_and_remediation_return_404(client: TestClient) -> None:
    assert client.get("/api/incidents/NOPE").status_code == 404
    assert client.post("/api/incidents/NOPE/investigate").status_code == 404
    assert client.get("/api/investigations/99999").status_code == 404
    assert client.post("/api/remediation/NOPE/approve").status_code == 404
    assert client.post("/api/remediation/NOPE/reject").status_code == 404


def test_invalid_incident_payload_returns_422(client: TestClient) -> None:
    resp = client.post(
        "/api/incidents",
        json={"incident_id": "", "severity": "unknown", "detected_anomaly": True},
    )
    assert resp.status_code == 422


def test_duplicate_approval_rejected(client: TestClient) -> None:
    sample_df = pd.DataFrame(
        {
            "timestamp": pd.date_range("2026-01-01 10:00:00", periods=5, freq="1min"),
            "cpu_usage": [40.0, 60.0, 85.0, 92.0, 95.0],
            "memory_usage": [50.0] * 5,
            "api_latency_ms": [40.0, 80.0, 160.0, 220.0, 250.0],
            "error_rate": [0.2] * 5,
            "db_connections": [60] * 5,
            "request_rate": [150.0] * 5,
            "disk_usage": [52.0] * 5,
            "network_io": [35.0] * 5,
        }
    )
    app.dependency_overrides[get_telemetry_df] = lambda: sample_df

    client.post(
        "/api/incidents",
        json={
            "incident_id": "INC-DUP-01",
            "timestamp": "2026-01-01T10:04:00",
            "severity": "high",
            "detected_anomaly": True,
            "affected_metrics": ["cpu_usage"],
        },
    )
    client.post("/api/incidents/INC-DUP-01/investigate")
    action_id = client.get("/api/remediation").json()[0]["action_id"]

    assert client.post(f"/api/remediation/{action_id}/approve").status_code == 200
    assert client.post(f"/api/remediation/{action_id}/approve").status_code == 400


def test_invalid_incident_id_characters_rejected(client: TestClient) -> None:
    resp = client.post(
        "/api/incidents",
        json={
            "incident_id": "../bad-id",
            "timestamp": "2026-01-01T10:00:00",
            "severity": "high",
            "detected_anomaly": True,
        },
    )
    assert resp.status_code == 422


def test_repository_rollback_on_sqlalchemy_error(tmp_path: Path) -> None:
    from unittest.mock import MagicMock
    from sqlalchemy.exc import SQLAlchemyError
    from src.agent.schemas import InvestigationReport
    from src.database import repository

    mock_db = MagicMock()
    mock_db.commit.side_effect = SQLAlchemyError("disk full")
    report = InvestigationReport(
        incident_id="INC-RB-01",
        summary="Test",
        confidence=0.5,
        investigation_status="completed",
    )
    with pytest.raises(SQLAlchemyError):
        repository.save_investigation(mock_db, report)
    mock_db.rollback.assert_called_once()
