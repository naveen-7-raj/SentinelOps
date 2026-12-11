"""Tests for multi-service feature engineering and experimental ML training."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.models.multi_service_features import (
    ALL_MULTI_SERVICE_FEATURES,
    EXCLUDED_MULTI_SERVICE_COLUMNS,
    build_multi_service_features,
)
from src.models.train_multi_service import train_multi_service_models
from src.simulation.multi_service_simulator import generate_multi_service_telemetry


def test_multi_service_features_no_future_leakage() -> None:
    df = generate_multi_service_telemetry(n_steps=60, seed=42)
    f1 = build_multi_service_features(df, window=5)

    df_mod = df.copy()
    cutoff = df_mod["timestamp"].unique()[30]
    df_mod.loc[df_mod["timestamp"] >= cutoff, "cpu_utilization"] = 99.0
    f2 = build_multi_service_features(df_mod, window=5)

    early1 = f1[f1["timestamp"] < cutoff][list(ALL_MULTI_SERVICE_FEATURES)].reset_index(drop=True)
    early2 = f2[f2["timestamp"] < cutoff][list(ALL_MULTI_SERVICE_FEATURES)].reset_index(drop=True)
    pd.testing.assert_frame_equal(early1, early2)

    for col in EXCLUDED_MULTI_SERVICE_COLUMNS:
        assert col not in ALL_MULTI_SERVICE_FEATURES


def test_train_multi_service_models_saves_artifacts(tmp_path: Path) -> None:
    summary = train_multi_service_models(n_steps=600, seed=42, output_dir=tmp_path / "ms_models")
    assert (tmp_path / "ms_models" / "multi_service_classifier.joblib").exists()
    assert (tmp_path / "ms_models" / "multi_service_metadata.json").exists()
    assert summary["selected_model"] in {"random_forest", "xgboost"}
    for split_name in ("train", "validation", "test"):
        assert len(summary["class_distributions"][split_name]) >= 2
