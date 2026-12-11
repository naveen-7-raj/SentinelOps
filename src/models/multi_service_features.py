"""Causal service-level and cross-service feature engineering for SentinelOps v0.3.0."""

from __future__ import annotations

import pandas as pd

from src.simulation.service_topology import ServiceTopology

RAW_METRIC_COLUMNS: tuple[str, ...] = (
    "cpu_utilization",
    "memory_utilization",
    "api_latency_ms",
    "error_rate",
    "request_throughput",
    "db_connections",
    "queue_depth",
    "network_latency_ms",
)

SERVICE_ROLLING_COLUMNS: tuple[str, ...] = (
    "cpu_rolling_mean",
    "latency_rolling_mean",
    "error_rate_rolling_mean",
    "latency_diff",
    "queue_depth_diff",
    "db_connections_diff",
)

CROSS_SERVICE_COLUMNS: tuple[str, ...] = (
    "downstream_max_latency_ms",
    "downstream_max_error_rate",
    "upstream_avg_latency_ms",
)

ALL_MULTI_SERVICE_FEATURES: tuple[str, ...] = (
    RAW_METRIC_COLUMNS + SERVICE_ROLLING_COLUMNS + CROSS_SERVICE_COLUMNS
)
EXCLUDED_MULTI_SERVICE_COLUMNS: tuple[str, ...] = (
    "timestamp",
    "service_name",
    "incident_type",
    "is_anomaly",
    "root_cause_service",
)


def build_multi_service_features(
    df: pd.DataFrame,
    topology: ServiceTopology | None = None,
    window: int = 5,
) -> pd.DataFrame:
    """Compute causal per-service rolling/diff and cross-service dependency features."""
    if window < 2:
        raise ValueError("Rolling window must be at least 2.")

    topo = topology or ServiceTopology()
    out = df.sort_values(["timestamp", "service_name"], kind="mergesort").reset_index(drop=True)

    # 1. Causal per-service rolling & diff features
    grp = out.groupby("service_name", sort=False)
    out["cpu_rolling_mean"] = grp["cpu_utilization"].transform(
        lambda s: s.rolling(window=window, min_periods=1).mean()
    )
    out["latency_rolling_mean"] = grp["api_latency_ms"].transform(
        lambda s: s.rolling(window=window, min_periods=1).mean()
    )
    out["error_rate_rolling_mean"] = grp["error_rate"].transform(
        lambda s: s.rolling(window=window, min_periods=1).mean()
    )
    out["latency_diff"] = grp["api_latency_ms"].transform(lambda s: s.diff().fillna(0.0))
    out["queue_depth_diff"] = grp["queue_depth"].transform(lambda s: s.diff().fillna(0.0))
    out["db_connections_diff"] = grp["db_connections"].transform(lambda s: s.diff().fillna(0.0))

    # 2. Same-timestamp cross-service dependency features (zero future leakage)
    lat_pivot = out.pivot(index="timestamp", columns="service_name", values="api_latency_ms")
    err_pivot = out.pivot(index="timestamp", columns="service_name", values="error_rate")

    down_lat_map: dict[str, pd.Series] = {}
    down_err_map: dict[str, pd.Series] = {}
    up_lat_map: dict[str, pd.Series] = {}

    for svc in topo.services:
        downstream = [d for d in topo.get_downstream(svc) if d in lat_pivot.columns]
        upstream = [u for u in topo.get_upstream(svc) if u in lat_pivot.columns]
        down_lat_map[svc] = lat_pivot[downstream].max(axis=1) if downstream else pd.Series(0.0, index=lat_pivot.index)
        down_err_map[svc] = err_pivot[downstream].max(axis=1) if downstream else pd.Series(0.0, index=err_pivot.index)
        up_lat_map[svc] = lat_pivot[upstream].mean(axis=1) if upstream else pd.Series(0.0, index=lat_pivot.index)

    down_lat_df = pd.DataFrame(down_lat_map).stack().rename("downstream_max_latency_ms")
    down_err_df = pd.DataFrame(down_err_map).stack().rename("downstream_max_error_rate")
    up_lat_df = pd.DataFrame(up_lat_map).stack().rename("upstream_avg_latency_ms")

    cross = pd.concat([down_lat_df, down_err_df, up_lat_df], axis=1).reset_index()
    cross = cross.rename(columns={"level_1": "service_name"})

    out = out.merge(cross, on=["timestamp", "service_name"], how="left")
    for col in CROSS_SERVICE_COLUMNS:
        out[col] = out[col].fillna(0.0)
    return out
