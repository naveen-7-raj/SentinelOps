"""Unit tests for the SentinelOps incident simulation engine."""

from __future__ import annotations

from pathlib import Path

import pytest

from src.simulation.incident_simulator import (
    INCIDENT_TYPES,
    TELEMETRY_COLUMNS,
    IncidentWindow,
    generate_baseline_telemetry,
    inject_incidents,
    run_simulation,
    validate_telemetry,
)


def test_baseline_telemetry_schema_and_bounds() -> None:
    df = generate_baseline_telemetry(n_records=200, seed=7)
    assert list(df.columns) == TELEMETRY_COLUMNS
    assert len(df) == 200
    assert (df["incident_type"] == "normal").all()
    assert (df["is_anomaly"] == 0).all()
    validate_telemetry(df)


def test_invalid_n_records_raises() -> None:
    with pytest.raises(ValueError, match="at least 100"):
        generate_baseline_telemetry(n_records=50)


def test_reproducibility_with_same_seed(tmp_path: Path) -> None:
    df1, meta1 = run_simulation(n_records=500, seed=123, output_dir=tmp_path / "run1")
    df2, meta2 = run_simulation(n_records=500, seed=123, output_dir=tmp_path / "run2")
    assert df1.equals(df2)
    assert meta1.equals(meta2)


def test_all_incident_types_present_in_full_run(tmp_path: Path) -> None:
    df, meta = run_simulation(n_records=5500, seed=42, output_dir=tmp_path)
    assert len(df) == 5500
    assert (tmp_path / "system_telemetry.csv").exists()
    assert (tmp_path / "incident_metadata.csv").exists()
    assert set(INCIDENT_TYPES).issubset(set(df["incident_type"].unique()))
    assert len(meta) >= 5
    validate_telemetry(df)

    # Verify final 15% test period contains normal + at least 2 distinct incident classes
    test_slice = df.iloc[int(len(df) * 0.85) :]
    test_classes = set(test_slice["incident_type"].unique())
    assert "normal" in test_classes
    assert len(test_classes - {"normal"}) >= 2


def test_invalid_incident_type_raises() -> None:
    df = generate_baseline_telemetry(n_records=200, seed=1)
    bad_window = IncidentWindow(
        incident_id="INC-BAD",
        incident_type="unknown_fault",
        start_idx=10,
        end_idx=30,
        severity=0.8,
        description="Invalid",
    )
    with pytest.raises(ValueError, match="Unsupported incident type"):
        inject_incidents(df, [bad_window])
