"""Reusable HTTP API client for the SentinelOps FastAPI backend."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

import requests


@dataclass
class ApiResponse:
    """Structured response wrapper from the SentinelOps API client."""

    ok: bool
    data: Any = None
    error: Optional[str] = None
    status_code: Optional[int] = None


class SentinelOpsClient:
    """Requests-based client with graceful offline and error handling."""

    def __init__(
        self,
        base_url: str = "http://127.0.0.1:8000",
        timeout: float = 5.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _request(self, method: str, path: str, **kwargs: Any) -> ApiResponse:
        url = f"{self.base_url}{path}"
        try:
            resp = requests.request(method, url, timeout=self.timeout, **kwargs)
        except requests.exceptions.ConnectionError:
            return ApiResponse(
                ok=False,
                error="Backend unavailable. Start the SentinelOps API server.",
            )
        except requests.exceptions.Timeout:
            return ApiResponse(
                ok=False,
                error=f"Request timed out after {self.timeout}s.",
            )
        except requests.exceptions.RequestException as exc:
            return ApiResponse(ok=False, error=f"Request failed: {exc}")

        try:
            payload = resp.json()
        except ValueError:
            return ApiResponse(
                ok=False,
                status_code=resp.status_code,
                error=f"Invalid JSON response from backend (HTTP {resp.status_code}).",
            )

        if not resp.ok:
            detail = payload.get("detail") if isinstance(payload, dict) else None
            return ApiResponse(
                ok=False,
                status_code=resp.status_code,
                error=detail or f"Backend returned HTTP {resp.status_code}.",
            )

        return ApiResponse(ok=True, data=payload, status_code=resp.status_code)

    def get_health(self) -> ApiResponse:
        return self._request("GET", "/api/health")

    def get_telemetry(self, limit: int = 200) -> ApiResponse:
        return self._request("GET", "/api/telemetry", params={"limit": limit})

    def get_incidents(
        self,
        severity: Optional[str] = None,
        status: Optional[str] = None,
    ) -> ApiResponse:
        params: dict[str, str] = {}
        if severity:
            params["severity"] = severity
        if status:
            params["status"] = status
        return self._request("GET", "/api/incidents", params=params)

    def create_incident(self, payload: dict[str, Any]) -> ApiResponse:
        return self._request("POST", "/api/incidents", json=payload)

    def predict_incident(self, payload: dict[str, Any]) -> ApiResponse:
        return self._request("POST", "/api/predict", json=payload)

    def investigate_incident(self, incident_id: str) -> ApiResponse:
        return self._request("POST", f"/api/incidents/{incident_id}/investigate")

    def get_investigations(self) -> ApiResponse:
        return self._request("GET", "/api/investigations")

    def get_investigation(self, investigation_id: int) -> ApiResponse:
        return self._request("GET", f"/api/investigations/{investigation_id}")

    def get_remediations(self) -> ApiResponse:
        return self._request("GET", "/api/remediation")

    def approve_remediation(self, action_id: str) -> ApiResponse:
        return self._request("POST", f"/api/remediation/{action_id}/approve")

    def reject_remediation(self, action_id: str) -> ApiResponse:
        return self._request("POST", f"/api/remediation/{action_id}/reject")

    def get_multi_service_topology(self) -> ApiResponse:
        return self._request("GET", "/api/multi-service/topology")

    def get_multi_service_health(self) -> ApiResponse:
        return self._request("GET", "/api/multi-service/health")

    def get_multi_service_telemetry(
        self, service_name: Optional[str] = None, limit: int = 120
    ) -> ApiResponse:
        params: dict[str, Any] = {"limit": limit}
        if service_name:
            params["service_name"] = service_name
        return self._request("GET", "/api/multi-service/telemetry", params=params)

    def get_live_telemetry_health(self) -> ApiResponse:
        return self._request("GET", "/api/live-telemetry/health")

    def get_live_telemetry_services(self) -> ApiResponse:
        return self._request("GET", "/api/live-telemetry/services")

    def get_live_telemetry_latest(
        self, service_name: Optional[str] = None, limit: int = 50
    ) -> ApiResponse:
        params: dict[str, Any] = {"limit": limit}
        if service_name:
            params["service_name"] = service_name
        return self._request("GET", "/api/live-telemetry/latest", params=params)

    def collect_live_telemetry(self) -> ApiResponse:
        return self._request("POST", "/api/live-telemetry/collect", json={})

    def get_detection_statistics(self) -> ApiResponse:
        return self._request("GET", "/api/detection/statistics")

    def get_detection_anomalies(self, limit: int = 20) -> ApiResponse:
        return self._request("GET", "/api/detection/anomalies", params={"limit": limit})

    def evaluate_live_detection(self) -> ApiResponse:
        return self._request("POST", "/api/detection/evaluate", json={})

    def get_docker_remediation_health(self) -> ApiResponse:
        return self._request("GET", "/api/remediation/docker/health")

    def get_docker_remediation_recommendations(self) -> ApiResponse:
        return self._request("GET", "/api/remediation/docker/recommendations")

    def approve_docker_remediation(self, remediation_id: str) -> ApiResponse:
        return self._request("POST", f"/api/remediation/docker/{remediation_id}/approve")

    def reject_docker_remediation(self, remediation_id: str) -> ApiResponse:
        return self._request("POST", f"/api/remediation/docker/{remediation_id}/reject")

    def investigate_multi_service(
        self, incident_id: str, incident_time: str, window_minutes: int = 30
    ) -> ApiResponse:
        return self._request(
            "POST",
            "/api/multi-service/investigate",
            json={
                "incident_id": incident_id,
                "incident_time": incident_time,
                "window_minutes": window_minutes,
            },
        )
