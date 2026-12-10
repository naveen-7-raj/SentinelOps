"""Temporal feature engineering and chronological splitting for SentinelOps.

Computes causal (past-and-current only) rolling statistics and first-order
differences independently within each chronological split to prevent any
future-data or cross-boundary leakage.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.preprocessing.data_processor import FEATURE_COLUMNS

DEFAULT_ROLLING_WINDOW: int = 10

ENGINEERED_FEATURE_COLUMNS: tuple[str, ...] = (
    "cpu_usage_rolling_mean",
    "cpu_usage_rolling_std",
    "memory_usage_rolling_mean",
    "memory_usage_change",
    "api_latency_rolling_mean",
    "api_latency_change",
    "error_rate_rolling_mean",
    "db_connections_rolling_mean",
    "db_connections_change",
    "request_rate_rolling_mean",
)

ALL_MODEL_FEATURES: tuple[str, ...] = FEATURE_COLUMNS + ENGINEERED_FEATURE_COLUMNS
EXCLUDED_COLUMNS: tuple[str, ...] = ("timestamp", "incident_type", "is_anomaly")


def _find_safe_split_index(df: pd.DataFrame, target_idx: int) -> int:
    """Adjust a split index to the nearest normal-operation row if inside an incident."""
    n = len(df)
    if target_idx <= 0 or target_idx >= n:
        raise ValueError(f"Invalid split index {target_idx} for dataset of length {n}.")
    if df.iloc[target_idx]["is_anomaly"] == 0 and df.iloc[target_idx - 1]["is_anomaly"] == 0:
        return target_idx

    for offset in range(1, n):
        right = target_idx + offset
        if right < n and df.iloc[right]["is_anomaly"] == 0 and df.iloc[right - 1]["is_anomaly"] == 0:
            return right
        left = target_idx - offset
        if left > 0 and df.iloc[left]["is_anomaly"] == 0 and df.iloc[left - 1]["is_anomaly"] == 0:
            return left
    return target_idx


def temporal_train_val_test_split(
    df: pd.DataFrame,
    train_frac: float = 0.70,
    val_frac: float = 0.15,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Split a chronologically ordered DataFrame into train, validation, and test sets."""
    if not df["timestamp"].is_monotonic_increasing:
        raise ValueError("Input DataFrame must be chronologically ordered before splitting.")
    if train_frac <= 0 or val_frac <= 0 or (train_frac + val_frac) >= 1.0:
        raise ValueError("Invalid split fractions: train_frac + val_frac must be in (0, 1).")

    n = len(df)
    raw_train_end = int(n * train_frac)
    raw_val_end = int(n * (train_frac + val_frac))

    train_end = _find_safe_split_index(df, raw_train_end)
    val_end = _find_safe_split_index(df, raw_val_end)
    if val_end <= train_end:
        raise ValueError("Validation split collapsed; dataset too small or too many contiguous incidents.")

    train_df = df.iloc[:train_end].copy().reset_index(drop=True)
    val_df = df.iloc[train_end:val_end].copy().reset_index(drop=True)
    test_df = df.iloc[val_end:].copy().reset_index(drop=True)
    return train_df, val_df, test_df


def add_temporal_features(
    df: pd.DataFrame,
    window: int = DEFAULT_ROLLING_WINDOW,
) -> pd.DataFrame:
    """Compute causal rolling and difference features using past/current rows only."""
    if window < 2:
        raise ValueError("Rolling window must be at least 2.")

    out = df.copy()
    out["cpu_usage_rolling_mean"] = out["cpu_usage"].rolling(window=window, min_periods=1).mean()
    out["cpu_usage_rolling_std"] = (
        out["cpu_usage"].rolling(window=window, min_periods=1).std(ddof=0).fillna(0.0)
    )
    out["memory_usage_rolling_mean"] = out["memory_usage"].rolling(window=window, min_periods=1).mean()
    out["memory_usage_change"] = out["memory_usage"].diff().fillna(0.0)
    out["api_latency_rolling_mean"] = out["api_latency_ms"].rolling(window=window, min_periods=1).mean()
    out["api_latency_change"] = out["api_latency_ms"].diff().fillna(0.0)
    out["error_rate_rolling_mean"] = out["error_rate"].rolling(window=window, min_periods=1).mean()
    out["db_connections_rolling_mean"] = (
        out["db_connections"].rolling(window=window, min_periods=1).mean()
    )
    out["db_connections_change"] = out["db_connections"].diff().fillna(0.0)
    out["request_rate_rolling_mean"] = out["request_rate"].rolling(window=window, min_periods=1).mean()
    return out


def run_feature_engineering(
    processed_path: str | Path = "data/processed/telemetry_dataset.csv",
    output_dir: str | Path = "data/processed",
    window: int = DEFAULT_ROLLING_WINDOW,
) -> dict[str, Any]:
    """Run chronological splitting and causal feature engineering, saving splits and metadata."""
    in_path = Path(processed_path)
    if not in_path.exists():
        raise FileNotFoundError(f"Processed telemetry dataset not found: {in_path}")

    df = pd.read_csv(in_path)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    df = df.sort_values("timestamp", kind="mergesort").reset_index(drop=True)

    train_raw, val_raw, test_raw = temporal_train_val_test_split(df)

    # Compute rolling features independently per split to prevent cross-boundary leakage
    train_df = add_temporal_features(train_raw, window=window)
    val_df = add_temporal_features(val_raw, window=window)
    test_df = add_temporal_features(test_raw, window=window)

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    train_df.to_csv(out_dir / "train.csv", index=False)
    val_df.to_csv(out_dir / "validation.csv", index=False)
    test_df.to_csv(out_dir / "test.csv", index=False)

    (out_dir / "feature_columns.json").write_text(
        json.dumps(list(ALL_MODEL_FEATURES), indent=2), encoding="utf-8"
    )

    config: dict[str, Any] = {
        "rolling_window": window,
        "target_proportions": {"train": 0.70, "validation": 0.15, "test": 0.15},
        "actual_counts": {
            "train": len(train_df),
            "validation": len(val_df),
            "test": len(test_df),
        },
        "excluded_columns": list(EXCLUDED_COLUMNS),
        "feature_count": len(ALL_MODEL_FEATURES),
    }
    (out_dir / "preprocessing_config.json").write_text(
        json.dumps(config, indent=2), encoding="utf-8"
    )
    return config


if __name__ == "__main__":
    summary = run_feature_engineering()
    print(json.dumps(summary, indent=2))
