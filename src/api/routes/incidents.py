"""Incident management endpoints."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from src.agent.schemas import Incident
from src.database import repository
from src.database.connection import get_db

router = APIRouter(prefix="/api", tags=["Incidents"])


def _serialize_incident(record) -> dict[str, object]:
    return {
        "incident_id": record.incident_id,
        "timestamp": record.timestamp.isoformat(),
        "severity": record.severity,
        "detected_anomaly": record.detected_anomaly,
        "affected_metrics": json.loads(record.affected_metrics_json),
        "predicted_incident_type": record.predicted_incident_type,
        "detection_confidence": record.detection_confidence,
        "status": record.status,
    }


@router.get("/incidents", summary="List recorded incidents")
def get_incidents(
    severity: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[dict[str, object]]:
    """Return recorded incidents with optional severity, status, and pagination."""
    records = repository.list_incidents(
        db, severity=severity, status=status_filter, limit=limit, offset=offset
    )
    return [_serialize_incident(r) for r in records]


@router.post("/incidents", status_code=status.HTTP_201_CREATED, summary="Create a new incident")
def create_incident(
    incident: Incident,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Validate and persist a new incident."""
    try:
        record = repository.create_incident(db, incident)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    return _serialize_incident(record)


@router.get("/incidents/{incident_id}", summary="Retrieve a single incident")
def get_incident_by_id(
    incident_id: str,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Retrieve one incident by incident_id."""
    record = repository.get_incident(db, incident_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )
    return _serialize_incident(record)
