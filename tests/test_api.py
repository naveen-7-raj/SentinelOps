"""API integration tests for SentinelOps using temporary SQLite databases."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.api.dependencies import get_telemetry_df
from src.api.main import app
from src.database.connection import create_db_engine, get_db, init_db


@pytest.fixture()
def client(tmp_path: Path):
    """Provide a TestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_sentinelops.db"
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


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["database_available"] is True
    assert data["agent_available"] is True


def test_telemetry_unavailable_returns_clear_status(client: TestClient) -> None:
    app.dependency_overrides[get_telemetry_df] = lambda: pd.DataFrame()
    resp = client.get("/api/telemetry")
    assert resp.status_code == 200
    data = resp.json()
    assert data["available"] is False
    assert data["count"] == 0


def test_incident_create_retrieve_and_duplicate_rejection(client: TestClient) -> None:
    payload = {
        "incident_id": "INC-TEST-01",
        "timestamp": "2026-01-01T10:09:00",
        "severity": "high",
        "detected_anomaly": True,
        "affected_metrics": ["cpu_usage", "api_latency_ms"],
    }
    resp = client.post("/api/incidents", json=payload)
    assert resp.status_code == 201
    assert resp.json()["incident_id"] == "INC-TEST-01"

    dup = client.post("/api/incidents", json=payload)
    assert dup.status_code == 409

    fetched = client.get("/api/incidents/INC-TEST-01")
    assert fetched.status_code == 200
    assert fetched.json()["severity"] == "high"


def test_investigate_insufficient_evidence_and_completed_flow(client: TestClient) -> None:
    app.dependency_overrides[get_telemetry_df] = lambda: pd.DataFrame()
    client.post(
        "/api/incidents",
        json={
            "incident_id": "INC-EMPTY-01",
            "timestamp": "2026-01-01T10:09:00",
            "severity": "medium",
            "detected_anomaly": True,
            "affected_metrics": ["cpu_usage"],
        },
    )
    resp = client.post("/api/incidents/INC-EMPTY-01/investigate")
    assert resp.status_code == 200
    assert resp.json()["report"]["investigation_status"] == "insufficient_evidence"


def test_remediation_approval_and_invalid_transition(client: TestClient) -> None:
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
            "incident_id": "INC-CPU-01",
            "timestamp": "2026-01-01T10:04:00",
            "severity": "high",
            "detected_anomaly": True,
            "affected_metrics": ["cpu_usage", "api_latency_ms"],
        },
    )
    inv_resp = client.post("/api/incidents/INC-CPU-01/investigate")
    assert inv_resp.status_code == 200
    assert inv_resp.json()["report"]["investigation_status"] == "completed"

    rems = client.get("/api/remediation").json()
    assert len(rems) >= 1
    action_id = rems[0]["action_id"]

    approve = client.post(f"/api/remediation/{action_id}/approve")
    assert approve.status_code == 200
    assert approve.json()["approval_status"] == "approved"

    invalid_reject = client.post(f"/api/remediation/{action_id}/reject")
    assert invalid_reject.status_code == 400
