"""Unit tests for temporal feature engineering and chronological splitting."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src.preprocessing.feature_engineering import (
    ALL_MODEL_FEATURES,
    ENGINEERED_FEATURE_COLUMNS,
    EXCLUDED_COLUMNS,
    add_temporal_features,
    run_feature_engineering,
    temporal_train_val_test_split,
)
from src.simulation.incident_simulator import generate_baseline_telemetry, run_simulation


def test_causal_rolling_no_future_leakage() -> None:
    df = generate_baseline_telemetry(n_records=100, seed=42)
    df_feat = add_temporal_features(df, window=5)

    # Modify a future row and verify earlier rows are completely unchanged
    df_modified = df.copy()
    df_modified.loc[50:, "cpu_usage"] = 99.0
    df_mod_feat = add_temporal_features(df_modified, window=5)

    pd.testing.assert_frame_equal(
        df_feat.iloc[:50][list(ENGINEERED_FEATURE_COLUMNS)],
        df_mod_feat.iloc[:50][list(ENGINEERED_FEATURE_COLUMNS)],
    )


def test_temporal_split_preserves_order_and_boundaries() -> None:
    df = generate_baseline_telemetry(n_records=200, seed=1)
    train_df, val_df, test_df = temporal_train_val_test_split(df)

    assert len(train_df) + len(val_df) + len(test_df) == 200
    assert train_df["timestamp"].max() < val_df["timestamp"].min()
    assert val_df["timestamp"].max() < test_df["timestamp"].min()


def test_end_to_end_feature_engineering_outputs(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    proc_dir = tmp_path / "processed"
    telemetry_df, _ = run_simulation(n_records=500, seed=42, output_dir=raw_dir)
    proc_dir.mkdir(parents=True, exist_ok=True)
    proc_file = proc_dir / "telemetry_dataset.csv"
    telemetry_df.to_csv(proc_file, index=False)

    config = run_feature_engineering(processed_path=proc_file, output_dir=proc_dir, window=10)

    assert (proc_dir / "train.csv").exists()
    assert (proc_dir / "validation.csv").exists()
    assert (proc_dir / "test.csv").exists()
    assert (proc_dir / "feature_columns.json").exists()
    assert (proc_dir / "preprocessing_config.json").exists()
    assert config["feature_count"] == len(ALL_MODEL_FEATURES)
    for col in EXCLUDED_COLUMNS:
        assert col not in ALL_MODEL_FEATURES
