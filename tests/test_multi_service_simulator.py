"""Unit tests for multi-service telemetry simulation and fault propagation."""

from __future__ import annotations

import pandas as pd

from src.simulation.multi_service_simulator import (
    MultiServiceFault,
    generate_multi_service_telemetry,
)
from src.simulation.service_topology import DEFAULT_SERVICES


def test_multi_service_generation_and_determinism() -> None:
    df1 = generate_multi_service_telemetry(n_steps=120, seed=42, faults=[])
    df2 = generate_multi_service_telemetry(n_steps=120, seed=42, faults=[])
    pd.testing.assert_frame_equal(df1, df2)
    assert set(df1["service_name"].unique()) == set(DEFAULT_SERVICES)
    assert len(df1) == 120 * len(DEFAULT_SERVICES)
    assert df1["timestamp"].is_monotonic_increasing


def test_fault_propagation_delay_and_root_cause_labels() -> None:
    fault = MultiServiceFault(
        fault_type="db_connection_exhaustion",
        initiating_service="database_service",
        start_step=30,
        duration_steps=20,
        propagation_delay_steps=3,
    )
    df = generate_multi_service_telemetry(n_steps=100, seed=7, faults=[fault])

    db_anom = df[(df["service_name"] == "database_service") & (df["is_anomaly"] == 1)]
    pay_anom = df[(df["service_name"] == "payment_service") & (df["is_anomaly"] == 1)]
    notif_anom = df[(df["service_name"] == "notification_service") & (df["is_anomaly"] == 1)]

    assert (db_anom["incident_type"] == "db_connection_exhaustion").all()
    assert (pay_anom["incident_type"] == "cascading_symptom").all()
    assert (pay_anom["root_cause_service"] == "database_service").all()
    assert pay_anom["timestamp"].min() > db_anom["timestamp"].min()
    assert notif_anom.empty


def test_all_four_default_scenarios_present() -> None:
    df = generate_multi_service_telemetry(n_steps=550, seed=42)
    types = set(df["incident_type"].unique())
    assert {
        "normal",
        "db_connection_exhaustion",
        "payment_latency_degradation",
        "auth_service_failure",
        "notification_queue_backlog",
        "cascading_symptom",
    }.issubset(types)
