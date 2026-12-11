"""Unit and API tests for SentinelOps v0.4.0 live telemetry ingestion."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.api.main import app
from src.database.connection import Base
from src.database.models import LiveTelemetryRecord
from src.telemetry.live_ingester import _normalize_prom_result, collect_live_telemetry

client = TestClient(app)


def test_normalize_prom_result_rejects_invalid_and_nan() -> None:
    assert _normalize_prom_result("up", {"metric": {}, "value": [1700000000, "NaN"]}) is None
    assert _normalize_prom_result("up", {"metric": {}, "value": [-1, "1"]}) is None
    valid = _normalize_prom_result(
        "sample_requests_total",
        {"metric": {"job": "sample-telemetry-service", "status": "200"}, "value": [1700000000, "5"]},
    )
    assert valid is not None
    assert valid["service_name"] == "sample-telemetry-service"
    assert valid["metric_value"] == 5.0
    assert valid["data_origin"] == "real_measured"


def test_collect_live_telemetry_deduplication_and_retention() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)

    mock_payload = {
        "status": "success",
        "data": {
            "result": [
                {"metric": {"job": "sample-telemetry-service"}, "value": [1700000000.0, "1.0"]},
                {"metric": {"job": "prometheus"}, "value": [1700000001.0, "1.0"]},
            ]
        },
    }

    with SessionLocal() as db:
        with (
            patch("src.telemetry.live_ingester.check_prometheus_ready", return_value=True),
            patch("src.telemetry.live_ingester._http_get_json", return_value=mock_payload),
        ):
            res1 = collect_live_telemetry(db, metrics_list=("up",), max_retention_rows=1)
            assert res1["ingested_count"] == 2
            res2 = collect_live_telemetry(db, metrics_list=("up",), max_retention_rows=1)
            assert res2["ingested_count"] == 0 or res2["skipped_duplicates"] >= 1
            remaining = db.query(LiveTelemetryRecord).count()
            assert remaining == 1


def test_collect_live_telemetry_prometheus_unavailable() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)
    with SessionLocal() as db:
        with patch("src.telemetry.live_ingester.check_prometheus_ready", return_value=False):
            res = collect_live_telemetry(db)
            assert res["status"] == "unavailable"
            assert res["prometheus_ready"] is False
            assert res["ingested_count"] == 0


def test_live_telemetry_api_endpoints() -> None:
    with patch("src.api.routes.live_telemetry.check_prometheus_ready", return_value=False):
        r_health = client.get("/api/live-telemetry/health")
        assert r_health.status_code == 200
        assert r_health.json()["prometheus_ready"] is False

    r_svc = client.get("/api/live-telemetry/services")
    assert r_svc.status_code == 200
    names = {s["service_name"] for s in r_svc.json()["services"]}
    assert "api_gateway" in names

    r_metrics = client.get("/api/live-telemetry/metrics")
    assert r_metrics.status_code == 200
    assert "sample_requests_total" in r_metrics.json()["tracked_metrics"]

    r_latest = client.get("/api/live-telemetry/latest?limit=10")
    assert r_latest.status_code == 200
    r_hist = client.get("/api/live-telemetry/history?limit=10&offset=0")
    assert r_hist.status_code == 200
