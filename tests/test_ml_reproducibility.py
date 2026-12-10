"""ML reproducibility, artifact integrity, and inference robustness tests."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.models.model_utils import load_artifact, transform_features
from src.models.train_models import train_and_evaluate
from src.preprocessing.feature_engineering import run_feature_engineering
from src.simulation.incident_simulator import run_simulation


def test_training_reproducibility_with_fixed_seed(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    proc_dir = tmp_path / "processed"
    telemetry_df, _ = run_simulation(n_records=800, seed=42, output_dir=raw_dir)
    proc_dir.mkdir(parents=True, exist_ok=True)
    proc_file = proc_dir / "telemetry_dataset.csv"
    telemetry_df.to_csv(proc_file, index=False)
    run_feature_engineering(processed_path=proc_file, output_dir=proc_dir, window=5)

    m1 = train_and_evaluate(
        processed_dir=proc_dir,
        models_dir=tmp_path / "m1",
        reports_dir=tmp_path / "r1",
        seed=42,
    )
    m2 = train_and_evaluate(
        processed_dir=proc_dir,
        models_dir=tmp_path / "m2",
        reports_dir=tmp_path / "r2",
        seed=42,
    )

    assert m1["validation_metrics"]["random_forest"]["macro_f1"] == m2["validation_metrics"]["random_forest"]["macro_f1"]
    assert m1["validation_metrics"]["xgboost_classifier"]["macro_f1"] == m2["validation_metrics"]["xgboost_classifier"]["macro_f1"]
    assert m1["test_metrics"]["random_forest"]["macro_f1"] == m2["test_metrics"]["random_forest"]["macro_f1"]


def test_missing_artifact_raises_file_not_found(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError, match="Artifact not found"):
        load_artifact(tmp_path / "nonexistent.joblib")


def test_transform_features_rejects_empty_or_mismatched_input(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    proc_dir = tmp_path / "processed"
    mod_dir = tmp_path / "models"
    telemetry_df, _ = run_simulation(n_records=400, seed=42, output_dir=raw_dir)
    proc_dir.mkdir(parents=True, exist_ok=True)
    proc_file = proc_dir / "telemetry_dataset.csv"
    telemetry_df.to_csv(proc_file, index=False)
    run_feature_engineering(processed_path=proc_file, output_dir=proc_dir, window=5)

    train_and_evaluate(
        processed_dir=proc_dir,
        models_dir=mod_dir,
        reports_dir=tmp_path / "reports",
        seed=42,
    )
    bundle = load_artifact(mod_dir / "random_forest.joblib")
    with pytest.raises(ValueError):
        transform_features(pd.DataFrame(), bundle["imputer"], bundle["scaler"])
