"""Tests for structured logging, correlation IDs, Prometheus metrics, and health probes."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import sessionmaker

from src.api.main import app
from src.database.connection import create_db_engine, get_db, init_db
from src.utils.logger import redact_sensitive


@pytest.fixture()
def obs_client(tmp_path: Path):
    db_file = tmp_path / "test_obs.db"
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
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_sensitive_data_redaction() -> None:
    msg = "connecting with password=supersecret token=abc123"
    redacted = redact_sensitive(msg)
    assert "supersecret" not in redacted
    assert "abc123" not in redacted
    assert "password=[REDACTED]" in redacted
    assert "token=[REDACTED]" in redacted


def test_liveness_readiness_and_correlation_id(obs_client: TestClient) -> None:
    live = obs_client.get("/api/health/live", headers={"X-Request-ID": "req-test-01"})
    assert live.status_code == 200
    assert live.json()["status"] == "alive"
    assert live.headers.get("X-Request-ID") == "req-test-01"

    ready = obs_client.get("/api/health/ready")
    assert ready.status_code == 200
    assert ready.json()["status"] == "ready"


def test_prometheus_metrics_endpoint(obs_client: TestClient) -> None:
    obs_client.get("/api/health/live")
    metrics = obs_client.get("/metrics")
    assert metrics.status_code == 200
    body = metrics.text
    assert "sentinelops_http_requests_total" in body
    assert "sentinelops_http_request_duration_seconds_sum" in body
    assert "sentinelops_uptime_seconds" in body
