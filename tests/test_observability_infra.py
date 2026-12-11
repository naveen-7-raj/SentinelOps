"""Focused validation tests for SentinelOps v0.4.0 local observability infrastructure."""

from __future__ import annotations

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def test_docker_compose_observability_structure() -> None:
    compose_path = ROOT / "docker-compose.yml"
    assert compose_path.exists(), "docker-compose.yml must exist"
    data = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
    services = data.get("services", {})
    assert {"otel-collector", "prometheus", "sample-service"}.issubset(services.keys())
    for svc in services.values():
        assert svc.get("privileged") is not True
        for port in svc.get("ports", []):
            assert str(port).startswith("127.0.0.1:"), f"Port must bind to localhost: {port}"


def test_prometheus_config_targets() -> None:
    prom_path = ROOT / "infra" / "prometheus" / "prometheus.yml"
    assert prom_path.exists()
    data = yaml.safe_load(prom_path.read_text(encoding="utf-8"))
    jobs = {j["job_name"] for j in data.get("scrape_configs", [])}
    assert {"prometheus", "otel-collector", "sample-telemetry-service"}.issubset(jobs)


def test_otel_collector_config_pipelines() -> None:
    otel_path = ROOT / "infra" / "otel" / "collector-config.yaml"
    assert otel_path.exists()
    data = yaml.safe_load(otel_path.read_text(encoding="utf-8"))
    assert "otlp" in data.get("receivers", {})
    assert "prometheus" in data.get("exporters", {})
    metrics_pipe = data.get("service", {}).get("pipelines", {}).get("metrics", {})
    assert "otlp" in metrics_pipe.get("receivers", [])
    assert "prometheus" in metrics_pipe.get("exporters", [])
