"""Unit and API tests for SentinelOps v0.4.0 real-time statistical detection."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.api.main import app
from src.database.connection import Base
from src.database.models import IncidentRecord, LiveTelemetryRecord
from src.detection.realtime_detector import check_ml_model_compatibility, evaluate_live_anomalies

client = TestClient(app)


def _seed_snapshot(db, ts: datetime, reqs: float, errs: float, lat_sum: float, lat_cnt: float) -> None:
    svc = "sample-telemetry-service"
    for idx, (m, v) in enumerate(
        [
            ("sample_requests_total", reqs),
            ("sample_errors_total", errs),
            ("sample_request_latency_seconds_sum", lat_sum),
            ("sample_request_latency_seconds_count", lat_cnt),
        ]
    ):
        db.add(
            LiveTelemetryRecord(
                timestamp=ts,
                service_name=svc,
                metric_name=m,
                metric_value=v,
                labels_json="{}",
                source="prometheus",
                data_origin="real_measured",
                sample_fingerprint=f"{ts.isoformat()}-{m}-{idx}",
            )
        )
    db.commit()


def test_ml_compatibility_honest_report() -> None:
    compat = check_ml_model_compatibility()
    assert compat["ml_compatible"] is False
    assert compat["required_features"] == 18
    assert compat["active_method"] == "statistical_anomaly_detection"


def test_detection_startup_normal_anomaly_dedup_and_recovery() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(bind=engine)

    t0 = datetime.now(timezone.utc) - timedelta(seconds=60)
    with SessionLocal() as db:
        # 1. Startup: insufficient observations
        _seed_snapshot(db, t0, 10, 0, 0.1, 10)
        r0 = evaluate_live_anomalies(db, min_observations=3)
        assert r0["status"] == "insufficient_telemetry"

        # 2. Normal baseline
        _seed_snapshot(db, t0 + timedelta(seconds=10), 20, 0, 0.2, 20)
        _seed_snapshot(db, t0 + timedelta(seconds=20), 30, 0, 0.3, 30)
        r1 = evaluate_live_anomalies(db, min_observations=3)
        assert r1["status"] == "normal"
        assert r1["anomaly_detected"] is False

        # 3. Error spike -> creates incident, second eval deduplicates
        _seed_snapshot(db, t0 + timedelta(seconds=30), 40, 8, 0.4, 40)
        r2 = evaluate_live_anomalies(db, min_observations=3)
        assert r2["status"] == "anomaly_detected"
        assert r2["incident_type"] == "http_error_spike"
        inc_id = r2["incident_id"]
        assert inc_id is not None

        r3 = evaluate_live_anomalies(db, min_observations=3)
        assert r3["incident_id"] == inc_id
        assert db.query(IncidentRecord).filter(IncidentRecord.status == "open").count() == 1

        # 4. Recovery -> resolves incident
        _seed_snapshot(db, t0 + timedelta(seconds=40), 50, 8, 0.5, 50)
        r4 = evaluate_live_anomalies(db, min_observations=3)
        assert r4["status"] == "normal"
        assert db.query(IncidentRecord).filter(IncidentRecord.status == "open").count() == 0
        assert db.query(IncidentRecord).filter(IncidentRecord.status == "resolved").count() == 1


def test_detection_api_endpoints() -> None:
    assert client.get("/api/detection/health").status_code == 200
    assert client.get("/api/detection/status").status_code == 200
    assert client.get("/api/detection/latest").status_code == 200
    assert client.get("/api/detection/anomalies").status_code == 200
    assert client.get("/api/detection/statistics").status_code == 200
    assert client.post("/api/detection/evaluate", json={}).status_code == 200
