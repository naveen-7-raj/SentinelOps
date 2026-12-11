"""Live telemetry feature extraction from persisted Prometheus records."""

from __future__ import annotations

from datetime import datetime, timezone
import math
import statistics
from typing import Any

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from src.database.models import LiveTelemetryRecord


def extract_service_live_features(
    db: Session,
    service_name: str = "sample-telemetry-service",
    window_limit: int = 60,
    stale_after_seconds: int = 120,
) -> dict[str, Any]:
    """Compute rolling baseline and rate features from genuine live telemetry."""
    rows = db.execute(
        select(LiveTelemetryRecord)
        .where(LiveTelemetryRecord.service_name == service_name)
        .order_by(desc(LiveTelemetryRecord.timestamp), desc(LiveTelemetryRecord.id))
        .limit(window_limit * 5)
    ).scalars().all()

    if not rows:
        return {
            "service_name": service_name,
            "observation_count": 0,
            "is_stale": True,
            "latest_timestamp": None,
            "data_origin": "real_measured",
        }

    # Group by timestamp ISO bucket (rounded to second)
    by_ts: dict[str, dict[str, float]] = {}
    latest_ts: datetime | None = None
    for r in reversed(rows):
        if latest_ts is None or r.timestamp > latest_ts:
            latest_ts = r.timestamp
        ts_key = r.timestamp.replace(microsecond=0).isoformat()
        bucket = by_ts.setdefault(ts_key, {})
        bucket[r.metric_name] = bucket.get(r.metric_name, 0.0) + float(r.metric_value)

    snapshots = [by_ts[k] for k in sorted(by_ts.keys())]
    obs_count = len(snapshots)

    latencies_ms: list[float] = []
    error_rates: list[float] = []
    for i in range(1, obs_count):
        prev, curr = snapshots[i - 1], snapshots[i]
        d_req = max(0.0, curr.get("sample_requests_total", 0.0) - prev.get("sample_requests_total", 0.0))
        d_err = max(0.0, curr.get("sample_errors_total", 0.0) - prev.get("sample_errors_total", 0.0))
        d_lat_sum = max(0.0, curr.get("sample_request_latency_seconds_sum", 0.0) - prev.get("sample_request_latency_seconds_sum", 0.0))
        d_lat_cnt = max(0.0, curr.get("sample_request_latency_seconds_count", 0.0) - prev.get("sample_request_latency_seconds_count", 0.0))
        if d_lat_cnt > 0:
            latencies_ms.append((d_lat_sum / d_lat_cnt) * 1000.0)
        if d_req > 0:
            error_rates.append(min(1.0, d_err / d_req))

    latest_snap = snapshots[-1]
    latest_lat_ms = latencies_ms[-1] if latencies_ms else 0.0
    latest_err_rate = error_rates[-1] if error_rates else 0.0

    base_lats = latencies_ms[:-1] if len(latencies_ms) > 1 else latencies_ms
    base_errs = error_rates[:-1] if len(error_rates) > 1 else error_rates

    mean_lat = statistics.mean(base_lats) if base_lats else 0.0
    std_lat = statistics.pstdev(base_lats) if len(base_lats) > 1 else 0.0
    mean_err = statistics.mean(base_errs) if base_errs else 0.0

    z_lat = (latest_lat_ms - mean_lat) / max(std_lat, 1.0) if base_lats else 0.0
    now_utc = datetime.now(timezone.utc)
    if latest_ts is not None and latest_ts.tzinfo is None:
        latest_ts = latest_ts.replace(tzinfo=timezone.utc)
    age_s = (now_utc - latest_ts).total_seconds() if latest_ts else 999999.0

    return {
        "service_name": service_name,
        "observation_count": obs_count,
        "latest_timestamp": latest_ts.isoformat() if latest_ts else None,
        "is_stale": age_s > stale_after_seconds,
        "total_requests": latest_snap.get("sample_requests_total", 0.0),
        "total_errors": latest_snap.get("sample_errors_total", 0.0),
        "latest_latency_ms": round(latest_lat_ms, 2),
        "baseline_mean_latency_ms": round(mean_lat, 2),
        "baseline_std_latency_ms": round(std_lat, 2),
        "latency_z_score": round(z_lat, 2) if math.isfinite(z_lat) else 0.0,
        "latest_error_rate": round(latest_err_rate, 4),
        "baseline_mean_error_rate": round(mean_err, 4),
        "data_origin": "real_measured",
    }
