"""Database repository for parameterized CRUD operations."""

from __future__ import annotations

import json
from typing import Optional

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from src.agent.schemas import Incident, InvestigationReport
from src.database.models import IncidentRecord, InvestigationRecord, RemediationRecord


def create_incident(db: Session, incident: Incident) -> IncidentRecord:
    """Persist a new incident, rejecting duplicate incident_id."""
    existing = db.get(IncidentRecord, incident.incident_id)
    if existing is not None:
        raise ValueError(f"Incident '{incident.incident_id}' already exists.")

    record = IncidentRecord(
        incident_id=incident.incident_id,
        timestamp=incident.timestamp,
        severity=incident.severity,
        detected_anomaly=incident.detected_anomaly,
        affected_metrics_json=json.dumps(incident.affected_metrics),
        predicted_incident_type=incident.predicted_incident_type,
        detection_confidence=incident.detection_confidence,
        status="open",
    )
    db.add(record)
    try:
        db.commit()
        db.refresh(record)
    except SQLAlchemyError:
        db.rollback()
        raise
    return record


def list_incidents(
    db: Session,
    severity: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> list[IncidentRecord]:
    """List incidents with optional severity, status, and pagination."""
    query = db.query(IncidentRecord)
    if severity is not None:
        query = query.filter(IncidentRecord.severity == severity)
    if status is not None:
        query = query.filter(IncidentRecord.status == status)
    return query.order_by(IncidentRecord.timestamp.desc()).offset(offset).limit(limit).all()


def get_incident(db: Session, incident_id: str) -> Optional[IncidentRecord]:
    """Retrieve a single incident by ID."""
    return db.get(IncidentRecord, incident_id)


def save_investigation(
    db: Session,
    report: InvestigationReport,
) -> InvestigationRecord:
    """Persist an investigation report and its remediation recommendations."""
    inv_record = InvestigationRecord(
        incident_id=report.incident_id,
        summary=report.summary,
        report_json=report.model_dump_json(),
        confidence=report.confidence,
        investigation_status=report.investigation_status,
    )
    db.add(inv_record)
    db.flush()

    for rec in report.recommended_actions:
        scoped_action_id = f"{report.incident_id}-{rec.action_id}"
        rem_record = RemediationRecord(
            action_id=scoped_action_id,
            investigation_id=inv_record.investigation_id,
            incident_id=report.incident_id,
            action=rec.action,
            reason=rec.reason,
            expected_effect=rec.expected_effect,
            risk_level=rec.risk_level,
            requires_human_approval=rec.requires_human_approval,
            approval_status=rec.approval_status,
        )
        db.merge(rem_record)

    inc_record = db.get(IncidentRecord, report.incident_id)
    if inc_record is not None:
        inc_record.status = (
            "investigated" if report.investigation_status == "completed" else "insufficient_evidence"
        )

    try:
        db.commit()
        db.refresh(inv_record)
    except SQLAlchemyError:
        db.rollback()
        raise
    return inv_record


def list_investigations(db: Session) -> list[InvestigationRecord]:
    """List all persisted investigations."""
    return db.query(InvestigationRecord).order_by(InvestigationRecord.created_at.desc()).all()


def get_investigation(db: Session, investigation_id: int) -> Optional[InvestigationRecord]:
    """Retrieve one investigation by ID."""
    return db.get(InvestigationRecord, investigation_id)


def list_remediations(db: Session) -> list[RemediationRecord]:
    """List all remediation recommendations."""
    return db.query(RemediationRecord).all()


def update_remediation_decision(
    db: Session,
    action_id: str,
    decision: str,
) -> RemediationRecord:
    """Update simulated approval status, preventing invalid state transitions."""
    record = db.get(RemediationRecord, action_id)
    if record is None:
        raise LookupError(f"Remediation action '{action_id}' not found.")
    if record.approval_status == decision:
        raise ValueError(f"Action '{action_id}' is already '{decision}'.")
    if record.approval_status == "approved" and decision == "rejected":
        raise ValueError("Cannot reject an already approved action.")
    if record.approval_status == "rejected" and decision == "approved":
        raise ValueError("Cannot approve an already rejected action.")

    record.approval_status = decision
    try:
        db.commit()
        db.refresh(record)
    except SQLAlchemyError:
        db.rollback()
        raise
    return record
