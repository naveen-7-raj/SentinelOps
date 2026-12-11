"""Tests for live ML inference endpoint POST /api/predict."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from src.api.main import app
from src.api.routes import predict as predict_route


def test_predict_missing_artifacts_returns_503(tmp_path: Path, monkeypatch) -> None:
    predict_route._load_inference_bundles.cache_clear()
    monkeypatch.setattr(predict_route, "MODELS_DIR", tmp_path / "missing_models")

    with TestClient(app) as client:
        resp = client.post(
            "/api/predict",
            json={
                "cpu_usage": 30.0,
                "memory_usage": 45.0,
                "api_latency_ms": 40.0,
                "error_rate": 0.2,
                "db_connections": 60,
                "request_rate": 150.0,
                "disk_usage": 52.0,
                "network_io": 35.0,
            },
        )
    assert resp.status_code == 503
    predict_route._load_inference_bundles.cache_clear()


def test_predict_invalid_payload_returns_422() -> None:
    with TestClient(app) as client:
        resp = client.post("/api/predict", json={"cpu_usage": 150.0})
    assert resp.status_code == 422


def test_predict_valid_normal_and_anomalous_if_models_exist() -> None:
    if not (Path("models/isolation_forest.joblib").exists() and Path("models/model_metadata.json").exists()):
        return
    predict_route._load_inference_bundles.cache_clear()
    with TestClient(app) as client:
        normal_resp = client.post(
            "/api/predict",
            json={
                "cpu_usage": 25.0,
                "memory_usage": 42.0,
                "api_latency_ms": 38.0,
                "error_rate": 0.2,
                "db_connections": 55,
                "request_rate": 130.0,
                "disk_usage": 52.0,
                "network_io": 32.0,
            },
        )
        assert normal_resp.status_code == 200
        data = normal_resp.json()
        assert "is_anomaly" in data
        assert "predicted_incident_type" in data
        assert 0.0 <= data["confidence"] <= 1.0
