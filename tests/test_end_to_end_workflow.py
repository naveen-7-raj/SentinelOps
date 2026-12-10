"""End-to-end integration tests for SentinelOps workflows."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.api.dependencies import get_telemetry_df
from src.api.main import app
from src.database.connection import create_db_engine, get_db, init_db
from src.simulation.incident_simulator import run_simulation


@pytest.fixture()
def e2e_client(tmp_path: Path):
    """Provide a TestClient with isolated SQLite DB and simulated telemetry."""
    db_file = tmp_path / "e2e_sentinelops.db"
    test_engine = create_db_engine(db_file)
    init_db(test_engine)
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    raw_dir = tmp_path / "raw"
    telemetry_df, _ = run_simulation(n_records=300, seed=42, output_dir=raw_dir)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_telemetry_df] = lambda: telemetry_df
    with TestClient(app) as client:
        yield client, telemetry_df
    app.dependency_overrides.clear()


def test_e2e_successful_investigation_and_approval(e2e_client) -> None:
    client, telemetry_df = e2e_client
    ts = pd.Timestamp(telemetry_df["timestamp"].iloc[50]).isoformat()

    create_resp = client.post(
        "/api/incidents",
        json={
            "incident_id": "INC-E2E-01",
            "timestamp": ts,
            "severity": "high",
            "detected_anomaly": True,
            "affected_metrics": ["cpu_usage", "api_latency_ms"],
        },
    )
    assert create_resp.status_code == 201

    inv_resp = client.post("/api/incidents/INC-E2E-01/investigate")
    assert inv_resp.status_code == 200
    inv_data = inv_resp.json()
    inv_id = inv_data["investigation_id"]
    report = inv_data["report"]
    assert report["investigation_status"] in {"completed", "insufficient_evidence"}

    # Verify investigation persistence
    fetched_inv = client.get(f"/api/investigations/{inv_id}")
    assert fetched_inv.status_code == 200
    assert fetched_inv.json()["incident_id"] == "INC-E2E-01"

    # If recommendations were generated, test approval and duplicate-approval rejection
    rems = client.get("/api/remediation").json()
    if rems:
        action_id = rems[0]["action_id"]
        assert rems[0]["requires_human_approval"] is True
        assert client.post(f"/api/remediation/{action_id}/approve").status_code == 200
        assert client.post(f"/api/remediation/{action_id}/approve").status_code == 400
        assert client.post(f"/api/remediation/{action_id}/reject").status_code == 400


def test_e2e_remediation_rejection_and_missing_telemetry(e2e_client) -> None:
    client, _ = e2e_client
    app.dependency_overrides[get_telemetry_df] = lambda: pd.DataFrame()

    client.post(
        "/api/incidents",
        json={
            "incident_id": "INC-E2E-EMPTY",
            "timestamp": "2026-01-01T01:00:00",
            "severity": "medium",
            "detected_anomaly": True,
            "affected_metrics": ["cpu_usage"],
        },
    )
    inv_resp = client.post("/api/incidents/INC-E2E-EMPTY/investigate")
    assert inv_resp.status_code == 200
    assert inv_resp.json()["report"]["investigation_status"] == "insufficient_evidence"

    # Duplicate incident rejected with 409
    dup = client.post(
        "/api/incidents",
        json={
            "incident_id": "INC-E2E-EMPTY",
            "timestamp": "2026-01-01T01:00:00",
            "severity": "medium",
            "detected_anomaly": True,
        },
    )
    assert dup.status_code == 409
