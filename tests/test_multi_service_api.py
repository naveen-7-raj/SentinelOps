"""API tests for multi-service topology, health, telemetry, and investigation."""

from __future__ import annotations

from fastapi.testclient import TestClient

from src.api.main import app


def test_multi_service_topology_and_health() -> None:
    with TestClient(app) as client:
        topo = client.get("/api/multi-service/topology")
        assert topo.status_code == 200
        assert len(topo.json()["services"]) == 6

        health = client.get("/api/multi-service/health")
        assert health.status_code == 200
        assert len(health.json()) == 6


def test_multi_service_telemetry_filtering_and_invalid_service() -> None:
    with TestClient(app) as client:
        ok = client.get("/api/multi-service/telemetry", params={"service_name": "database_service", "limit": 10})
        assert ok.status_code == 200
        assert ok.json()["count"] == 10
        assert all(r["service_name"] == "database_service" for r in ok.json()["records"])

        bad = client.get("/api/multi-service/telemetry", params={"service_name": "unknown_svc"})
        assert bad.status_code == 400


def test_multi_service_investigation_endpoint() -> None:
    with TestClient(app) as client:
        resp = client.post(
            "/api/multi-service/investigate",
            json={
                "incident_id": "INC-MS-API-01",
                "incident_time": "2026-01-01T01:40:00",
                "window_minutes": 30,
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["incident_id"] == "INC-MS-API-01"
        assert "affected_services" in data
