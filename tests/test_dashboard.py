"""Unit tests for the SentinelOps dashboard API client and data helpers."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

import requests

from src.dashboard.api_client import SentinelOpsClient
from src.dashboard.components.incident_table import filter_incidents
from src.dashboard.components.telemetry_charts import prepare_telemetry_frame


def test_api_client_success() -> None:
    mock_resp = MagicMock()
    mock_resp.ok = True
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"status": "ok"}

    with patch("requests.request", return_value=mock_resp):
        client = SentinelOpsClient("http://127.0.0.1:8000")
        res = client.get_health()
        assert res.ok is True
        assert res.data == {"status": "ok"}


def test_api_client_connection_error() -> None:
    with patch("requests.request", side_effect=requests.exceptions.ConnectionError("refused")):
        client = SentinelOpsClient()
        res = client.get_health()
        assert res.ok is False
        assert "Backend unavailable" in (res.error or "")


def test_api_client_invalid_json() -> None:
    mock_resp = MagicMock()
    mock_resp.ok = True
    mock_resp.status_code = 200
    mock_resp.json.side_effect = ValueError("No JSON")

    with patch("requests.request", return_value=mock_resp):
        client = SentinelOpsClient()
        res = client.get_health()
        assert res.ok is False
        assert "Invalid JSON" in (res.error or "")


def test_prepare_telemetry_frame_empty_and_non_empty() -> None:
    assert prepare_telemetry_frame([]).empty
    df = prepare_telemetry_frame(
        [
            {"timestamp": "2026-01-01 10:01:00", "cpu_usage": 50.0},
            {"timestamp": "2026-01-01 10:00:00", "cpu_usage": 40.0},
        ]
    )
    assert len(df) == 2
    assert df.index.is_monotonic_increasing


def test_filter_incidents() -> None:
    sample = [
        {"incident_id": "1", "severity": "high", "status": "open", "predicted_incident_type": "cpu_spike"},
        {"incident_id": "2", "severity": "low", "status": "investigated", "predicted_incident_type": "memory_leak"},
    ]
    assert len(filter_incidents(sample, severity="high")) == 1
    assert len(filter_incidents(sample, status="investigated")) == 1
    assert len(filter_incidents(sample, incident_type="cpu_spike")) == 1


def test_remediation_approve_and_reject_calls() -> None:
    mock_resp = MagicMock()
    mock_resp.ok = True
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"action_id": "ACT-1", "approval_status": "approved"}

    with patch("requests.request", return_value=mock_resp) as mock_req:
        client = SentinelOpsClient()
        res = client.approve_remediation("ACT-1")
        assert res.ok is True
        mock_req.assert_called_once()
        assert "/api/remediation/ACT-1/approve" in mock_req.call_args[0][1]

    mock_resp.json.return_value = {"action_id": "ACT-1", "approval_status": "rejected"}
    with patch("requests.request", return_value=mock_resp) as mock_req:
        client = SentinelOpsClient()
        res = client.reject_remediation("ACT-1")
        assert res.ok is True
        assert "/api/remediation/ACT-1/reject" in mock_req.call_args[0][1]
