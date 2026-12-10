"""Evidence collector that coordinates deterministic tools for an incident."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.agent.schemas import Evidence, Incident
from src.agent.tools import (
    VALID_METRICS,
    get_correlated_metrics,
    get_incident_timeline,
    get_metric_statistics,
    get_service_health,
)


def collect_incident_evidence(
    incident: Incident,
    telemetry_df: pd.DataFrame,
    window_minutes: int = 30,
) -> tuple[list[Evidence], dict[str, dict[str, Any]], list[dict[str, str]]]:
    """Gather structured evidence, metric statistics, and timeline for an incident."""
    metrics_to_inspect = [m for m in incident.affected_metrics if m in VALID_METRICS]
    if not metrics_to_inspect:
        metrics_to_inspect = ["cpu_usage", "memory_usage", "api_latency_ms", "error_rate", "db_connections"]

    evidence_list: list[Evidence] = []
    stats_by_metric: dict[str, dict[str, Any]] = {}

    for idx, metric in enumerate(metrics_to_inspect, start=1):
        stats = get_metric_statistics(telemetry_df, metric, incident.timestamp, window_minutes)
        stats_by_metric[metric] = stats
        if stats.get("available"):
            evidence_list.append(
                Evidence(
                    evidence_id=f"EV-{idx:03d}",
                    source="get_metric_statistics",
                    observation=(
                        f"{metric} latest={stats['latest']:.2f}, mean={stats['mean']:.2f}, "
                        f"max={stats['max']:.2f}, recent_change={stats['recent_change']:+.2f}"
                    ),
                    timestamp=incident.timestamp,
                    relevance=0.85,
                    related_metric=metric,
                )
            )

    health = get_service_health(telemetry_df, incident.timestamp, window_minutes=15)
    if health.get("available"):
        evidence_list.append(
            Evidence(
                evidence_id=f"EV-{len(evidence_list) + 1:03d}",
                source="get_service_health",
                observation=f"Service status={health['status']}, warnings={health['warnings']}",
                timestamp=incident.timestamp,
                relevance=0.75,
                related_metric=None,
            )
        )

    if metrics_to_inspect:
        corr = get_correlated_metrics(telemetry_df, metrics_to_inspect[0], incident.timestamp, window_minutes)
        if corr.get("available") and corr["correlated"]:
            evidence_list.append(
                Evidence(
                    evidence_id=f"EV-{len(evidence_list) + 1:03d}",
                    source="get_correlated_metrics",
                    observation=f"Correlated with {metrics_to_inspect[0]}: {corr['correlated']}",
                    timestamp=incident.timestamp,
                    relevance=0.70,
                    related_metric=metrics_to_inspect[0],
                )
            )

    timeline = get_incident_timeline(telemetry_df, metrics_to_inspect, incident.timestamp, window_minutes)
    return evidence_list, stats_by_metric, timeline
