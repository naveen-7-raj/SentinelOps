"""Deterministic, local, read-only investigation tools for SentinelOps."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.preprocessing.data_processor import FEATURE_COLUMNS

VALID_METRICS: tuple[str, ...] = FEATURE_COLUMNS


def _validate_metric(metric: str) -> None:
    if metric not in VALID_METRICS:
        raise ValueError(f"Invalid metric '{metric}'. Valid metrics: {VALID_METRICS}")


def _filter_window(
    df: pd.DataFrame,
    incident_time: datetime,
    window_minutes: int,
) -> pd.DataFrame:
    if df.empty or "timestamp" not in df.columns:
        return pd.DataFrame()
    ts = pd.to_datetime(df["timestamp"])
    end_ts = pd.Timestamp(incident_time)
    start_ts = end_ts - pd.Timedelta(minutes=window_minutes)
    mask = (ts >= start_ts) & (ts <= end_ts)
    return df.loc[mask].sort_values("timestamp").copy()


def get_metric_history(
    df: pd.DataFrame,
    metric: str,
    incident_time: datetime,
    window_minutes: int = 30,
) -> dict[str, Any]:
    """Retrieve recent historical values for a requested telemetry metric."""
    _validate_metric(metric)
    window_df = _filter_window(df, incident_time, window_minutes)
    if window_df.empty:
        return {"available": False, "metric": metric, "values": [], "timestamps": []}
    return {
        "available": True,
        "metric": metric,
        "timestamps": [str(t) for t in window_df["timestamp"].tolist()],
        "values": [float(v) for v in window_df[metric].tolist()],
    }


def get_metric_statistics(
    df: pd.DataFrame,
    metric: str,
    incident_time: datetime,
    window_minutes: int = 30,
) -> dict[str, Any]:
    """Calculate mean, max, min, std, and recent change for a metric."""
    _validate_metric(metric)
    window_df = _filter_window(df, incident_time, window_minutes)
    if window_df.empty:
        return {"available": False, "metric": metric}
    vals = window_df[metric].astype(float)
    recent_change = float(vals.iloc[-1] - vals.iloc[0]) if len(vals) > 1 else 0.0
    return {
        "available": True,
        "metric": metric,
        "count": int(len(vals)),
        "mean": float(vals.mean()),
        "max": float(vals.max()),
        "min": float(vals.min()),
        "std": float(vals.std(ddof=0)),
        "latest": float(vals.iloc[-1]),
        "recent_change": recent_change,
    }


def get_correlated_metrics(
    df: pd.DataFrame,
    target_metric: str,
    incident_time: datetime,
    window_minutes: int = 30,
    threshold: float = 0.6,
) -> dict[str, Any]:
    """Identify metrics that changed in correlation with target_metric."""
    _validate_metric(target_metric)
    window_df = _filter_window(df, incident_time, window_minutes)
    if len(window_df) < 3:
        return {"available": False, "target_metric": target_metric, "correlated": {}}

    numeric_cols = [c for c in VALID_METRICS if c in window_df.columns]
    corr_series = window_df[numeric_cols].corr()[target_metric].drop(labels=[target_metric], errors="ignore")
    correlated = {
        str(k): round(float(v), 3)
        for k, v in corr_series.items()
        if pd.notna(v) and abs(float(v)) >= threshold
    }
    return {"available": True, "target_metric": target_metric, "correlated": correlated}


def get_incident_timeline(
    df: pd.DataFrame,
    metrics: list[str],
    incident_time: datetime,
    window_minutes: int = 30,
) -> list[dict[str, str]]:
    """Build a chronological sequence of observed metric states."""
    for m in metrics:
        _validate_metric(m)
    window_df = _filter_window(df, incident_time, window_minutes)
    if window_df.empty:
        return []

    timeline: list[dict[str, str]] = []
    sample_indices = np.linspace(0, len(window_df) - 1, min(5, len(window_df)), dtype=int)
    for idx in sorted(set(sample_indices.tolist())):
        row = window_df.iloc[idx]
        summary_parts = [f"{m}={row[m]:.2f}" for m in metrics if m in row]
        timeline.append(
            {
                "timestamp": str(row["timestamp"]),
                "event": ", ".join(summary_parts),
            }
        )
    return timeline


def get_recent_incidents(
    metadata_path: str | Path = "data/raw/incident_metadata.csv",
    limit: int = 5,
) -> dict[str, Any]:
    """Retrieve previous incidents from local metadata if available."""
    path = Path(metadata_path)
    if not path.exists():
        return {"available": False, "incidents": [], "reason": "Metadata file not found."}
    meta_df = pd.read_csv(path)
    if meta_df.empty:
        return {"available": False, "incidents": [], "reason": "Metadata file is empty."}
    records = meta_df.tail(limit).to_dict(orient="records")
    return {"available": True, "incidents": records}


def get_service_health(
    df: pd.DataFrame,
    incident_time: datetime,
    window_minutes: int = 15,
) -> dict[str, Any]:
    """Produce a health summary based only on available telemetry."""
    window_df = _filter_window(df, incident_time, window_minutes)
    if window_df.empty:
        return {"available": False, "status": "unknown", "reason": "No telemetry in window."}

    latest = window_df.iloc[-1]
    warnings: list[str] = []
    if float(latest.get("cpu_usage", 0.0)) > 80.0:
        warnings.append("high_cpu")
    if float(latest.get("memory_usage", 0.0)) > 85.0:
        warnings.append("high_memory")
    if float(latest.get("api_latency_ms", 0.0)) > 500.0:
        warnings.append("high_latency")
    if float(latest.get("error_rate", 0.0)) > 5.0:
        warnings.append("elevated_errors")
    if float(latest.get("db_connections", 0.0)) > 400.0:
        warnings.append("high_db_connections")

    status = "degraded" if warnings else "healthy"
    return {"available": True, "status": status, "warnings": warnings}
