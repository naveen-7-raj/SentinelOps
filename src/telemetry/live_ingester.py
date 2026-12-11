"""Prometheus live telemetry ingester with deduplication and bounded retention."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import math
import os
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from src.database.models import LiveTelemetryRecord
from src.utils.logger import get_logger

logger = get_logger("sentinelops.live_telemetry")

DEFAULT_PROMETHEUS_URL = os.getenv("PROMETHEUS_URL", "http://127.0.0.1:9090")
TRACKED_METRICS: tuple[str, ...] = (
    "up",
    "sample_requests_total",
    "sample_errors_total",
    "sample_request_latency_seconds_sum",
    "sample_request_latency_seconds_count",
)
TOPOLOGY_SERVICES: tuple[str, ...] = (
    "api_gateway",
    "auth_service",
    "user_service",
    "payment_service",
    "database_service",
    "notification_service",
)


def _http_get_json(url: str, timeout: float = 3.0) -> dict[str, Any]:
    req = urllib.request.Request(url, method="GET")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def check_prometheus_ready(prometheus_url: str = DEFAULT_PROMETHEUS_URL, timeout: float = 2.5) -> bool:
    """Return True if Prometheus /-/ready responds HTTP 200."""
    try:
        req = urllib.request.Request(f"{prometheus_url.rstrip('/')}/-/ready", method="GET")
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status == 200
    except Exception:
        return False


def _make_fingerprint(service_name: str, metric_name: str, labels_json: str, ts_epoch: float) -> str:
    raw = f"{service_name}|{metric_name}|{labels_json}|{round(ts_epoch, 3)}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:64]


def _normalize_prom_result(metric_name: str, item: dict[str, Any]) -> dict[str, Any] | None:
    labels = dict(item.get("metric") or {})
    value_pair = item.get("value")
    if not isinstance(value_pair, list) or len(value_pair) != 2:
        return None
    try:
        ts_epoch = float(value_pair[0])
        val = float(value_pair[1])
    except (TypeError, ValueError):
        return None
    if not (math.isfinite(ts_epoch) and math.isfinite(val)) or ts_epoch <= 0:
        return None

    service_name = str(labels.get("job") or labels.get("service_name") or "unknown_service")
    labels.pop("__name__", None)
    labels_json = json.dumps(labels, sort_keys=True)
    ts_dt = datetime.fromtimestamp(ts_epoch, tz=timezone.utc)
    fingerprint = _make_fingerprint(service_name, metric_name, labels_json, ts_epoch)

    return {
        "timestamp": ts_dt,
        "service_name": service_name,
        "metric_name": metric_name,
        "metric_value": val,
        "labels_json": labels_json,
        "source": "prometheus",
        "data_origin": "real_measured",
        "sample_fingerprint": fingerprint,
    }


def collect_live_telemetry(
    db: Session,
    prometheus_url: str = DEFAULT_PROMETHEUS_URL,
    metrics_list: tuple[str, ...] = TRACKED_METRICS,
    max_retention_rows: int = 5000,
) -> dict[str, Any]:
    """Query Prometheus for tracked metrics, deduplicate, and persist to SQLite."""
    if not check_prometheus_ready(prometheus_url):
        return {
            "status": "unavailable",
            "prometheus_ready": False,
            "ingested_count": 0,
            "skipped_duplicates": 0,
            "error": "Prometheus is unavailable or not ready.",
        }

    ingested = 0
    duplicates = 0
    errors: list[str] = []

    for metric_name in metrics_list:
        query_url = f"{prometheus_url.rstrip('/')}/api/v1/query?{urllib.parse.urlencode({'query': metric_name})}"
        try:
            payload = _http_get_json(query_url)
        except Exception as exc:
            errors.append(f"{metric_name}: {exc}")
            continue

        if payload.get("status") != "success":
            continue

        results = payload.get("data", {}).get("result", [])
        for item in results:
            norm = _normalize_prom_result(metric_name, item)
            if norm is None:
                continue
            exists = db.execute(
                select(LiveTelemetryRecord.id).where(
                    LiveTelemetryRecord.sample_fingerprint == norm["sample_fingerprint"]
                )
            ).scalar_one_or_none()
            if exists is not None:
                duplicates += 1
                continue

            db.add(LiveTelemetryRecord(**norm))
            ingested += 1

    if ingested > 0:
        db.commit()
        _enforce_retention(db, max_rows=max_retention_rows)

    return {
        "status": "ok" if not errors else "partial",
        "prometheus_ready": True,
        "ingested_count": ingested,
        "skipped_duplicates": duplicates,
        "errors": errors,
        "collected_at": datetime.now(timezone.utc).isoformat(),
    }


def _enforce_retention(db: Session, max_rows: int = 5000) -> None:
    total = db.execute(select(func.count(LiveTelemetryRecord.id))).scalar_one()
    if total <= max_rows:
        return
    excess = total - max_rows
    oldest_ids = db.execute(
        select(LiveTelemetryRecord.id)
        .order_by(LiveTelemetryRecord.timestamp.asc(), LiveTelemetryRecord.id.asc())
        .limit(excess)
    ).scalars().all()
    if oldest_ids:
        db.execute(delete(LiveTelemetryRecord).where(LiveTelemetryRecord.id.in_(oldest_ids)))
        db.commit()
