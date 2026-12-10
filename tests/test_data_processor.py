"""Unit tests for the SentinelOps data preprocessing and validation pipeline."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.preprocessing.data_processor import (
    handle_missing_and_duplicates,
    normalize_types,
    run_preprocessing,
    validate_processed_telemetry,
)
from src.simulation.incident_simulator import generate_baseline_telemetry, run_simulation


def test_run_preprocessing_end_to_end(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    proc_file = tmp_path / "processed" / "telemetry_dataset.csv"
    rep_file = tmp_path / "reports" / "preprocessing_report.json"

    run_simulation(n_records=300, seed=42, output_dir=raw_dir)
    df, report = run_preprocessing(
        raw_path=raw_dir / "system_telemetry.csv",
        processed_path=proc_file,
        report_path=rep_file,
    )

    assert proc_file.exists()
    assert rep_file.exists()
    assert report["original_record_count"] == 300
    assert report["processed_record_count"] == 300
    assert report["duplicate_timestamp_count"] == 0
    assert all(report["validation_results"].values())
    assert df["timestamp"].is_monotonic_increasing


def test_missing_values_and_duplicates_handled() -> None:
    df = generate_baseline_telemetry(n_records=120, seed=10)
    # Introduce a duplicate row and a missing numeric value
    dup_row = df.iloc[[5]].copy()
    df_dirty = pd.concat([df, dup_row], ignore_index=True)
    df_dirty.loc[10, "cpu_usage"] = None

    norm = normalize_types(df_dirty)
    cleaned, missing_summary, dup_count = handle_missing_and_duplicates(norm)

    assert missing_summary["cpu_usage"] == 1
    assert dup_count == 1
    assert len(cleaned) == 120
    validate_processed_telemetry(cleaned)


def test_invalid_metric_range_raises() -> None:
    df = generate_baseline_telemetry(n_records=100, seed=5)
    df.loc[0, "cpu_usage"] = 150.0
    with pytest.raises(ValueError, match="outside valid range"):
        validate_processed_telemetry(df)


def test_invalid_label_raises() -> None:
    df = generate_baseline_telemetry(n_records=100, seed=5)
    df.loc[0, "incident_type"] = "bad_label"
    with pytest.raises(ValueError, match="Invalid incident_type"):
        validate_processed_telemetry(df)
