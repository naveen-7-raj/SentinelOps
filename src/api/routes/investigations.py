"""Incident investigation endpoints."""

from __future__ import annotations

import json

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.agent.investigation_engine import InvestigationEngine
from src.agent.schemas import Incident
from src.api.dependencies import get_investigation_engine, get_telemetry_df
from src.database import repository
from src.database.connection import get_db

router = APIRouter(prefix="/api", tags=["Investigations"])


@router.post(
    "/incidents/{incident_id}/investigate",
    summary="Run autonomous investigation for an incident",
)
def investigate_incident(
    incident_id: str,
    db: Session = Depends(get_db),
    df: pd.DataFrame = Depends(get_telemetry_df),
    engine: InvestigationEngine = Depends(get_investigation_engine),
) -> dict[str, object]:
    """Run the InvestigationEngine on a persisted incident and save the report."""
    record = repository.get_incident(db, incident_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found.",
        )

    incident = Incident(
        incident_id=record.incident_id,
        timestamp=record.timestamp,
        severity=record.severity,  # type: ignore[arg-type]
        detected_anomaly=record.detected_anomaly,
        affected_metrics=json.loads(record.affected_metrics_json),
        predicted_incident_type=record.predicted_incident_type,
        detection_confidence=record.detection_confidence,
    )

    report = engine.investigate(incident=incident, telemetry_df=df)
    inv_record = repository.save_investigation(db, report)

    return {
        "investigation_id": inv_record.investigation_id,
        "report": report.model_dump(mode="json"),
    }


@router.get("/investigations", summary="List previous investigations")
def list_investigations(db: Session = Depends(get_db)) -> list[dict[str, object]]:
    """Return summary list of persisted investigations."""
    records = repository.list_investigations(db)
    return [
        {
            "investigation_id": r.investigation_id,
            "incident_id": r.incident_id,
            "summary": r.summary,
            "confidence": r.confidence,
            "investigation_status": r.investigation_status,
            "created_at": r.created_at.isoformat(),
        }
        for r in records
    ]


@router.get("/investigations/{investigation_id}", summary="Retrieve a complete investigation report")
def get_investigation_by_id(
    investigation_id: int,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Retrieve a full investigation report by investigation_id."""
    record = repository.get_investigation(db, investigation_id)
    if record is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Investigation '{investigation_id}' not found.",
        )
    return {
        "investigation_id": record.investigation_id,
        "incident_id": record.incident_id,
        "created_at": record.created_at.isoformat(),
        "report": json.loads(record.report_json),
    }
