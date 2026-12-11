"""Narrowly scoped Docker SDK integration for SentinelOps v0.4.0."""

from __future__ import annotations

from typing import Any
import urllib.request

ALLOWED_SERVICE_CONTAINERS: dict[str, str] = {
    "sample-telemetry-service": "sentinelops-sample-service",
}
ALLOWED_ACTIONS: frozenset[str] = frozenset({"restart_container"})


def _get_docker_client(timeout: int = 5):
    import docker

    return docker.from_env(timeout=timeout)


def check_docker_health() -> dict[str, Any]:
    """Check local Docker Engine connectivity."""
    try:
        client = _get_docker_client(timeout=3)
        ping = client.ping()
        return {"docker_available": bool(ping), "error": None}
    except Exception as exc:
        return {"docker_available": False, "error": str(exc)}


def inspect_allowlisted_container(service_name: str) -> dict[str, Any]:
    """Inspect an allowlisted service's Docker container metadata."""
    container_name = ALLOWED_SERVICE_CONTAINERS.get(service_name)
    if not container_name:
        raise ValueError(f"Service '{service_name}' is not in the remediation allowlist.")

    client = _get_docker_client(timeout=5)
    container = client.containers.get(container_name)
    attrs = container.attrs or {}
    state = attrs.get("State", {})
    health = state.get("Health", {})
    return {
        "service_name": service_name,
        "container_name": container_name,
        "container_id": container.id,
        "status": container.status,
        "health_status": health.get("Status", "none"),
        "restart_count": attrs.get("RestartCount", 0),
    }


def restart_allowlisted_container(
    service_name: str,
    expected_container_id: str,
    timeout: int = 15,
) -> dict[str, Any]:
    """Restart an allowlisted container after verifying its container ID."""
    container_name = ALLOWED_SERVICE_CONTAINERS.get(service_name)
    if not container_name:
        raise ValueError(f"Service '{service_name}' is not allowlisted.")

    client = _get_docker_client(timeout=timeout)
    container = client.containers.get(container_name)
    if container.id != expected_container_id:
        raise ValueError(
            f"Container ID mismatch: expected {expected_container_id[:12]}, got {container.id[:12]}"
        )

    container.restart(timeout=10)
    container.reload()
    return {
        "container_id": container.id,
        "status": container.status,
        "restarted": True,
    }


def verify_sample_service_recovery(health_url: str = "http://127.0.0.1:8081/health", timeout: float = 5.0) -> bool:
    """Verify the sample-service HTTP /health endpoint responds 200."""
    try:
        req = urllib.request.Request(health_url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False
