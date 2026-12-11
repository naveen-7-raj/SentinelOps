"""End-to-end multi-service failure simulation and investigation tests."""

from __future__ import annotations

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.agent.multi_service_investigator import MultiServiceInvestigator
from src.api.main import app
from src.simulation.multi_service_simulator import (
    MultiServiceFault,
    generate_multi_service_telemetry,
)


@pytest.mark.parametrize(
    "fault_type,root_service,expected_excluded",
    [
        ("db_connection_exhaustion", "database_service", "notification_service"),
        ("payment_latency_degradation", "payment_service", "notification_service"),
        ("auth_service_failure", "auth_service", "payment_service"),
        ("notification_queue_backlog", "notification_service", "payment_service"),
    ],
)
def test_e2e_all_four_multi_service_scenarios(
    fault_type: str, root_service: str, expected_excluded: str
) -> None:
    fault = MultiServiceFault(
        fault_type=fault_type,
        initiating_service=root_service,
        start_step=20,
        duration_steps=20,
        propagation_delay_steps=2,
    )
    df = generate_multi_service_telemetry(n_steps=70, seed=42, faults=[fault])
    inc_time = pd.Timestamp(df["timestamp"].unique()[35]).to_pydatetime()

    res = MultiServiceInvestigator().investigate(f"INC-{fault_type}", inc_time, df)
    assert res.insufficient_evidence is False
    assert res.primary_root_cause_service == root_service
    assert expected_excluded not in res.affected_services


def test_e2e_multi_service_api_roundtrip() -> None:
    with TestClient(app) as client:
        assert client.get("/api/multi-service/topology").status_code == 200
        assert len(client.get("/api/multi-service/health").json()) == 6
        inv = client.post(
            "/api/multi-service/investigate",
            json={
                "incident_id": "INC-E2E-MS-01",
                "incident_time": "2026-01-01T01:40:00",
                "window_minutes": 30,
            },
        )
        assert inv.status_code == 200
        assert inv.json()["primary_root_cause_service"] == "database_service"
