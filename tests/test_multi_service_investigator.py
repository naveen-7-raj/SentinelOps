"""Tests for dependency-aware multi-service investigation engine."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.agent.multi_service_investigator import MultiServiceInvestigator
from src.simulation.multi_service_simulator import (
    MultiServiceFault,
    generate_multi_service_telemetry,
)


def test_db_cascading_failure_identifies_database_service(tmp_path: Path) -> None:
    fault = MultiServiceFault(
        fault_type="db_connection_exhaustion",
        initiating_service="database_service",
        start_step=20,
        duration_steps=20,
        propagation_delay_steps=2,
    )
    df = generate_multi_service_telemetry(n_steps=80, seed=42, faults=[fault])
    inc_time = pd.Timestamp(df["timestamp"].unique()[35]).to_pydatetime()

    inv = MultiServiceInvestigator(models_dir=tmp_path / "no_models", window_minutes=30)
    res = inv.investigate("INC-MS-01", inc_time, df)

    assert res.insufficient_evidence is False
    assert res.primary_root_cause_service == "database_service"
    assert res.cascading_failure_detected is True
    assert "notification_service" not in res.affected_services


def test_insufficient_evidence_on_empty_or_normal_telemetry(tmp_path: Path) -> None:
    inv = MultiServiceInvestigator(models_dir=tmp_path / "no_models")
    empty_res = inv.investigate("INC-EMPTY", pd.Timestamp("2026-01-01").to_pydatetime(), pd.DataFrame())
    assert empty_res.insufficient_evidence is True
    assert empty_res.investigation_confidence == 0.0

    normal_df = generate_multi_service_telemetry(n_steps=50, seed=1, faults=[])
    norm_res = inv.investigate(
        "INC-NORM", pd.Timestamp(normal_df["timestamp"].iloc[-1]).to_pydatetime(), normal_df
    )
    assert norm_res.insufficient_evidence is True
