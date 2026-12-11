"""FastAPI routes for live Prometheus/OpenTelemetry telemetry ingestion."""

from __future__ import annotations

import json
from typing import Any, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import LiveTelemetryRecord
from src.telemetry.live_ingester import (
    DEFAULT_PROMETHEUS_URL,
    TOPOLOGY_SERVICES,
    TRACKED_METRICS,
    check_prometheus_ready,
    collect_live_telemetry,
)

router = APIRouter(prefix="/api/live-telemetry", tags=["Live Telemetry"])


class CollectRequest(BaseModel):
    prometheus_url: str = Field(default=DEFAULT_PROMETHEUS_URL, min_length=7, max_length=256)
    max_retention_rows: int = Field(default=5000, ge=100, le=50000)


def _serialize_record(row: LiveTelemetryRecord) -> dict[str, Any]:
    try:
        labels = json.loads(row.labels_json) if row.labels_json else {}
    except json.JSONDecodeError:
        labels = {}
    return {
        "id": row.id,
        "timestamp": row.timestamp.isoformat(),
        "service_name": row.service_name,
        "metric_name": row.metric_name,
        "metric_value": row.metric_value,
        "labels": labels,
        "source": row.source,
        "data_origin": row.data_origin,
        "collected_at": row.collected_at.isoformat() if row.collected_at else None,
    }


@router.get("/health", summary="Live telemetry infrastructure health")
def live_telemetry_health(db: Session = Depends(get_db)) -> dict[str, Any]:
    prom_ok = check_prometheus_ready()
    latest_row = db.execute(
        select(LiveTelemetryRecord).order_by(desc(LiveTelemetryRecord.collected_at)).limit(1)
    ).scalar_one_or_none()
    return {
        "status": "ok" if prom_ok else "degraded",
        "prometheus_ready": prom_ok,
        "prometheus_url": DEFAULT_PROMETHEUS_URL,
        "last_collected_at": latest_row.collected_at.isoformat() if latest_row and latest_row.collected_at else None,
        "data_origin": "real_measured",
    }


@router.get("/services", summary="Monitored live services and topology availability")
def live_telemetry_services(db: Session = Depends(get_db)) -> dict[str, Any]:
    up_rows = db.execute(
        select(LiveTelemetryRecord)
        .where(LiveTelemetryRecord.metric_name == "up")
        .order_by(desc(LiveTelemetryRecord.timestamp))
        .limit(50)
    ).scalars().all()

    latest_by_service: dict[str, dict[str, Any]] = {}
    for row in up_rows:
        if row.service_name not in latest_by_service:
            latest_by_service[row.service_name] = {
                "service_name": row.service_name,
                "available": row.metric_value >= 1.0,
                "last_seen": row.timestamp.isoformat(),
                "data_origin": row.data_origin,
            }

    for topo_svc in TOPOLOGY_SERVICES:
        if topo_svc not in latest_by_service:
            latest_by_service[topo_svc] = {
                "service_name": topo_svc,
                "available": False,
                "last_seen": None,
                "data_origin": "not_instrumented",
            }

    return {"services": list(latest_by_service.values())}


@router.get("/latest", summary="Latest ingested live telemetry records")
def live_telemetry_latest(
    service_name: Optional[str] = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(LiveTelemetryRecord).order_by(desc(LiveTelemetryRecord.timestamp), desc(LiveTelemetryRecord.id))
    if service_name:
        stmt = stmt.where(LiveTelemetryRecord.service_name == service_name)
    rows = db.execute(stmt.limit(limit)).scalars().all()
    return {"count": len(rows), "records": [_serialize_record(r) for r in rows]}


@router.get("/history", summary="Paginated historical live telemetry")
def live_telemetry_history(
    service_name: Optional[str] = Query(default=None, max_length=64),
    metric_name: Optional[str] = Query(default=None, max_length=128),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    stmt = select(LiveTelemetryRecord).order_by(desc(LiveTelemetryRecord.timestamp), desc(LiveTelemetryRecord.id))
    if service_name:
        stmt = stmt.where(LiveTelemetryRecord.service_name == service_name)
    if metric_name:
        stmt = stmt.where(LiveTelemetryRecord.metric_name == metric_name)
    rows = db.execute(stmt.offset(offset).limit(limit)).scalars().all()
    return {"count": len(rows), "offset": offset, "records": [_serialize_record(r) for r in rows]}


@router.post("/collect", summary="Trigger bounded live telemetry collection from Prometheus")
def trigger_live_collection(
    body: Optional[CollectRequest] = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    req = body or CollectRequest()
    return collect_live_telemetry(
        db=db,
        prometheus_url=req.prometheus_url,
        max_retention_rows=req.max_retention_rows,
    )


@router.get("/metrics", summary="Tracked live telemetry metric definitions")
def live_telemetry_metrics() -> dict[str, Any]:
    return {"tracked_metrics": list(TRACKED_METRICS), "data_origin": "real_measured"}
