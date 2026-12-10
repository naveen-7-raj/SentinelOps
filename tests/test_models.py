"""Unit tests for SentinelOps ML training, evaluation, and leakage prevention."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.models.evaluate_models import evaluate_isolation_forest, evaluate_supervised_classifier
from src.models.model_utils import (
    EXCLUDED_COLUMNS,
    load_artifact,
    load_feature_columns,
    load_split_data,
    save_artifact,
)
from src.models.train_models import train_and_evaluate
from src.preprocessing.feature_engineering import run_feature_engineering
from src.simulation.incident_simulator import run_simulation


def test_load_feature_columns_rejects_excluded(tmp_path: Path) -> None:
    bad_file = tmp_path / "feature_columns.json"
    bad_file.write_text(json.dumps(["cpu_usage", "is_anomaly"]), encoding="utf-8")
    with pytest.raises(ValueError, match="Forbidden column"):
        load_feature_columns(bad_file)


def test_artifact_save_and_load(tmp_path: Path) -> None:
    payload = {"weights": [1.0, 2.0, 3.0], "seed": 42}
    path = save_artifact(payload, tmp_path / "test_model.joblib")
    loaded = load_artifact(path)
    assert loaded == payload


def test_evaluation_metrics_shapes() -> None:
    y_true = np.array([0, 1, 2, 0, 1, 2])
    y_pred = np.array([0, 1, 1, 0, 1, 2])
    res = evaluate_supervised_classifier(y_true, y_pred, ["a", "b", "c"])
    assert 0.0 <= res["macro_f1"] <= 1.0
    assert len(res["confusion_matrix"]) == 3

    if_res = evaluate_isolation_forest(np.array([0, 0, 1, 1]), np.array([1, 1, -1, 1]))
    assert 0.0 <= if_res["f1_score"] <= 1.0
    assert len(if_res["confusion_matrix"]) == 2


def test_end_to_end_training_on_small_fixture(tmp_path: Path) -> None:
    raw_dir = tmp_path / "raw"
    proc_dir = tmp_path / "processed"
    mod_dir = tmp_path / "models"
    rep_dir = tmp_path / "reports"

    telemetry_df, _ = run_simulation(n_records=600, seed=42, output_dir=raw_dir)
    proc_dir.mkdir(parents=True, exist_ok=True)
    proc_file = proc_dir / "telemetry_dataset.csv"
    telemetry_df.to_csv(proc_file, index=False)
    run_feature_engineering(processed_path=proc_file, output_dir=proc_dir, window=5)

    feature_cols = load_feature_columns(proc_dir / "feature_columns.json")
    X_train, _, _ = load_split_data(proc_dir / "train.csv", feature_cols)
    for col in EXCLUDED_COLUMNS:
        assert col not in X_train.columns

    metadata = train_and_evaluate(
        processed_dir=proc_dir,
        models_dir=mod_dir,
        reports_dir=rep_dir,
        seed=42,
    )
    assert (mod_dir / "isolation_forest.joblib").exists()
    assert (mod_dir / "random_forest.joblib").exists()
    assert (mod_dir / "xgboost_classifier.joblib").exists()
    assert (mod_dir / "model_metadata.json").exists()
    assert (rep_dir / "model_comparison.csv").exists()
    assert metadata["selected_supervised_model"] in {"random_forest", "xgboost_classifier"}
