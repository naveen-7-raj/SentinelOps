"""Dataset engineering and validation pipeline for SentinelOps.

Loads raw infrastructure telemetry, validates schema, data types, metric
bounds, labels, and chronological ordering, handles missing/duplicate records
without data leakage, and outputs a clean processed dataset and report.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.simulation.incident_simulator import (
    INCIDENT_TYPES,
    METRIC_BOUNDS,
    TELEMETRY_COLUMNS,
)

NUMERIC_FLOAT_COLUMNS: tuple[str, ...] = (
    "cpu_usage",
    "memory_usage",
    "api_latency_ms",
    "error_rate",
    "request_rate",
    "disk_usage",
    "network_io",
)
NUMERIC_INT_COLUMNS: tuple[str, ...] = ("db_connections",)
FEATURE_COLUMNS: tuple[str, ...] = NUMERIC_FLOAT_COLUMNS + NUMERIC_INT_COLUMNS
LABEL_COLUMNS: tuple[str, ...] = ("incident_type", "is_anomaly")


def load_raw_telemetry(raw_path: str | Path = "data/raw/system_telemetry.csv") -> pd.DataFrame:
    """Load raw telemetry CSV without modifying the source file."""
    path = Path(raw_path)
    if not path.exists():
        raise FileNotFoundError(f"Raw telemetry file not found: {path}")
    df = pd.read_csv(path)
    missing_cols = [col for col in TELEMETRY_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Raw telemetry is missing required columns: {missing_cols}")
    return df[TELEMETRY_COLUMNS].copy()


def normalize_types(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize column data types for timestamps, numeric features, and labels."""
    out = df.copy()
    out["timestamp"] = pd.to_datetime(out["timestamp"], errors="coerce")

    for col in NUMERIC_FLOAT_COLUMNS:
        out[col] = pd.to_numeric(out[col], errors="coerce").astype(float)
    for col in NUMERIC_INT_COLUMNS:
        out[col] = pd.to_numeric(out[col], errors="coerce")

    out["incident_type"] = out["incident_type"].astype(str).str.strip()
    out["is_anomaly"] = pd.to_numeric(out["is_anomaly"], errors="coerce")
    return out


def handle_missing_and_duplicates(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, int], int]:
    """Handle missing values and duplicate timestamps in chronological order.

    Uses forward-fill (then backward-fill for leading NaNs) on numeric features
    after sorting chronologically to avoid future data leakage.
    """
    missing_summary = {col: int(df[col].isna().sum()) for col in df.columns}

    # Drop rows with invalid/missing timestamps or labels
    out = df.dropna(subset=["timestamp", "incident_type", "is_anomaly"]).copy()

    # Sort chronologically before deduplication or forward-filling
    out = out.sort_values("timestamp", kind="mergesort").reset_index(drop=True)

    duplicate_count = int(out.duplicated(subset=["timestamp"], keep="first").sum())
    if duplicate_count > 0:
        out = out.drop_duplicates(subset=["timestamp"], keep="first").reset_index(drop=True)

    # Chronological imputation for numeric features
    for col in FEATURE_COLUMNS:
        if out[col].isna().any():
            out[col] = out[col].ffill().bfill()

    for col in NUMERIC_INT_COLUMNS:
        out[col] = out[col].round().astype(int)
    out["is_anomaly"] = out["is_anomaly"].astype(int)

    return out, missing_summary, duplicate_count


def validate_processed_telemetry(df: pd.DataFrame) -> dict[str, Any]:
    """Validate processed telemetry for nulls, ordering, ranges, and labels."""
    if df.empty:
        raise ValueError("Processed telemetry dataset is empty.")
    if df.isna().any().any():
        raise ValueError("Processed telemetry still contains NaN values.")
    if not df["timestamp"].is_monotonic_increasing:
        raise ValueError("Processed timestamps are not chronologically ordered.")
    if df["timestamp"].duplicated().any():
        raise ValueError("Processed telemetry contains duplicate timestamps.")

    # Validate metric ranges
    for col, (low, high) in METRIC_BOUNDS.items():
        if (df[col] < low).any() or (df[col] > high).any():
            raise ValueError(f"Metric '{col}' has values outside valid range [{low}, {high}].")

    # Validate labels
    unknown_labels = set(df["incident_type"].unique()) - set(INCIDENT_TYPES)
    if unknown_labels:
        raise ValueError(f"Invalid incident_type labels found: {sorted(unknown_labels)}")

    if not set(df["is_anomaly"].unique()).issubset({0, 1}):
        raise ValueError("is_anomaly must contain only 0 and 1.")

    normal_mismatch = ((df["incident_type"] == "normal") & (df["is_anomaly"] != 0)).any()
    anomaly_mismatch = ((df["incident_type"] != "normal") & (df["is_anomaly"] != 1)).any()
    if normal_mismatch or anomaly_mismatch:
        raise ValueError("Inconsistent mapping between incident_type and is_anomaly.")

    return {
        "schema_valid": True,
        "chronological_order_valid": True,
        "metric_ranges_valid": True,
        "labels_valid": True,
        "no_missing_values": True,
        "no_duplicate_timestamps": True,
    }


def run_preprocessing(
    raw_path: str | Path = "data/raw/system_telemetry.csv",
    processed_path: str | Path = "data/processed/telemetry_dataset.csv",
    report_path: str | Path = "reports/preprocessing_report.json",
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Execute the full preprocessing and validation pipeline."""
    raw_df = load_raw_telemetry(raw_path)
    original_count = len(raw_df)

    normalized_df = normalize_types(raw_df)
    cleaned_df, missing_summary, duplicate_count = handle_missing_and_duplicates(normalized_df)
    validation_results = validate_processed_telemetry(cleaned_df)

    out_file = Path(processed_path)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    cleaned_df.to_csv(out_file, index=False)

    incident_dist = {
        str(k): int(v) for k, v in cleaned_df["incident_type"].value_counts().items()
    }

    report: dict[str, Any] = {
        "original_record_count": original_count,
        "processed_record_count": len(cleaned_df),
        "missing_value_summary": missing_summary,
        "duplicate_timestamp_count": duplicate_count,
        "incident_distribution": incident_dist,
        "validation_results": validation_results,
    }

    rep_file = Path(report_path)
    rep_file.parent.mkdir(parents=True, exist_ok=True)
    rep_file.write_text(json.dumps(report, indent=2), encoding="utf-8")

    return cleaned_df, report


if __name__ == "__main__":
    processed_df, summary_report = run_preprocessing()
    print(f"Processed {len(processed_df)} records.")
    print(json.dumps(summary_report, indent=2))
