"""FastAPI routes for real-time statistical anomaly detection."""

from __future__ import annotations

from typing import Any, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import IncidentRecord
from src.detection.live_features import extract_service_live_features
from src.detection.realtime_detector import check_ml_model_compatibility, evaluate_live_anomalies

router = APIRouter(prefix="/api/detection", tags=["Real-Time Detection"])


class EvaluateRequest(BaseModel):
    service_name: str = Field(default="sample-telemetry-service", min_length=1, max_length=64)
    latency_threshold_ms: float = Field(default=100.0, ge=1.0, le=10000.0)
    error_rate_threshold: float = Field(default=0.20, ge=0.01, le=1.0)


@router.get("/health", summary="Detection engine health and ML compatibility")
def detection_health() -> dict[str, Any]:
    return {
        "status": "ok",
        "compatibility": check_ml_model_compatibility(),
    }


@router.get("/status", summary="Current detection engine status")
def detection_status(
    service_name: str = Query(default="sample-telemetry-service", max_length=64),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    features = extract_service_live_features(db, service_name=service_name)
    return {
        "service_name": service_name,
        "detection_method": "statistical_anomaly_detection",
        "observation_count": features["observation_count"],
        "is_stale": features["is_stale"],
        "latest_timestamp": features["latest_timestamp"],
    }


@router.get("/latest", summary="Latest extracted live features")
def detection_latest(
    service_name: str = Query(default="sample-telemetry-service", max_length=64),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return extract_service_live_features(db, service_name=service_name)


@router.get("/anomalies", summary="Recent live-detected incidents")
def detection_anomalies(
    limit: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    rows = db.execute(
        select(IncidentRecord)
        .where(IncidentRecord.incident_id.like("INC-LIVE-%"))
        .order_by(desc(IncidentRecord.timestamp))
        .limit(limit)
    ).scalars().all()
    return {
        "count": len(rows),
        "anomalies": [
            {
                "incident_id": r.incident_id,
                "timestamp": r.timestamp.isoformat(),
                "severity": r.severity,
                "incident_type": r.predicted_incident_type,
                "status": r.status,
                "detection_method": "statistical_anomaly_detection",
            }
            for r in rows
        ],
    }


@router.get("/statistics", summary="Detection summary statistics")
def detection_statistics(db: Session = Depends(get_db)) -> dict[str, Any]:
    all_live = db.execute(
        select(IncidentRecord).where(IncidentRecord.incident_id.like("INC-LIVE-%"))
    ).scalars().all()
    open_count = sum(1 for r in all_live if r.status == "open")
    resolved_count = sum(1 for r in all_live if r.status == "resolved")
    return {
        "total_live_incidents": len(all_live),
        "open_live_incidents": open_count,
        "resolved_live_incidents": resolved_count,
        "detection_method": "statistical_anomaly_detection",
    }


@router.post("/evaluate", summary="Run bounded real-time anomaly evaluation")
def detection_evaluate(
    body: Optional[EvaluateRequest] = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    req = body or EvaluateRequest()
    return evaluate_live_anomalies(
        db=db,
        service_name=req.service_name,
        latency_threshold_ms=req.latency_threshold_ms,
        error_rate_threshold=req.error_rate_threshold,
    )
