"""Policy-based human-approved Docker remediation lifecycle."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
import time
from typing import Any
import uuid

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from src.database.models import DockerRemediationRecord
from src.remediation.docker_client import (
    ALLOWED_ACTIONS,
    ALLOWED_SERVICE_CONTAINERS,
    inspect_allowlisted_container,
    restart_allowlisted_container,
    verify_sample_service_recovery,
)


def create_remediation_request(
    db: Session,
    incident_id: str,
    target_service: str,
    proposed_action: str,
    reason: str,
    evidence: dict[str, Any] | None = None,
    ttl_minutes: int = 15,
) -> DockerRemediationRecord:
    """Create a PENDING_APPROVAL remediation request for an allowlisted target."""
    if target_service not in ALLOWED_SERVICE_CONTAINERS:
        raise ValueError(f"Target service '{target_service}' is not allowlisted.")
    if proposed_action not in ALLOWED_ACTIONS:
        raise ValueError(f"Action '{proposed_action}' is not allowlisted.")

    info = inspect_allowlisted_container(target_service)
    now = datetime.now(timezone.utc)
    rec = DockerRemediationRecord(
        remediation_id=f"REM-DOCKER-{uuid.uuid4().hex[:8].upper()}",
        incident_id=incident_id,
        target_service=target_service,
        container_name=info["container_name"],
        container_id=info["container_id"],
        proposed_action=proposed_action,
        reason=reason,
        evidence_json=json.dumps(evidence or {}),
        container_state=info["status"],
        approval_status="PENDING_APPROVAL",
        recovery_verified=False,
        created_at=now,
        expires_at=now + timedelta(minutes=ttl_minutes),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return rec


def approve_and_execute_remediation(db: Session, remediation_id: str) -> DockerRemediationRecord:
    """Explicitly approve and execute an allowlisted Docker remediation."""
    rec = db.get(DockerRemediationRecord, remediation_id)
    if rec is None:
        raise ValueError(f"Remediation '{remediation_id}' not found.")

    if rec.approval_status in {"SUCCEEDED", "EXECUTING"}:
        return rec
    if rec.approval_status in {"REJECTED", "CANCELLED", "EXPIRED"}:
        raise ValueError(f"Cannot approve remediation in state '{rec.approval_status}'.")

    now = datetime.now(timezone.utc)
    exp = rec.expires_at.replace(tzinfo=timezone.utc) if rec.expires_at.tzinfo is None else rec.expires_at
    if now > exp:
        rec.approval_status = "EXPIRED"
        db.commit()
        raise ValueError("Remediation request has expired.")

    if rec.target_service not in ALLOWED_SERVICE_CONTAINERS or rec.proposed_action not in ALLOWED_ACTIONS:
        raise ValueError("Remediation target or action is not allowlisted.")

    rec.approval_status = "APPROVED"
    db.commit()

    rec.approval_status = "EXECUTING"
    db.commit()

    try:
        result = restart_allowlisted_container(
            service_name=rec.target_service,
            expected_container_id=rec.container_id,
        )
        # Brief wait for uvicorn inside container to bind
        time.sleep(2.0)
        healthy = verify_sample_service_recovery()
        rec.recovery_verified = healthy
        rec.execution_result = json.dumps({"docker": result, "app_healthy": healthy})
        rec.approval_status = "SUCCEEDED" if healthy else "FAILED"
    except Exception as exc:
        rec.execution_result = json.dumps({"error": str(exc)})
        rec.approval_status = "FAILED"
        rec.recovery_verified = False

    db.commit()
    db.refresh(rec)
    return rec


def reject_remediation(db: Session, remediation_id: str) -> DockerRemediationRecord:
    rec = db.get(DockerRemediationRecord, remediation_id)
    if rec is None:
        raise ValueError(f"Remediation '{remediation_id}' not found.")
    if rec.approval_status != "PENDING_APPROVAL":
        raise ValueError(f"Cannot reject remediation in state '{rec.approval_status}'.")
    rec.approval_status = "REJECTED"
    db.commit()
    db.refresh(rec)
    return rec


def cancel_remediation(db: Session, remediation_id: str) -> DockerRemediationRecord:
    rec = db.get(DockerRemediationRecord, remediation_id)
    if rec is None:
        raise ValueError(f"Remediation '{remediation_id}' not found.")
    if rec.approval_status not in {"PENDING_APPROVAL", "APPROVED"}:
        raise ValueError(f"Cannot cancel remediation in state '{rec.approval_status}'.")
    rec.approval_status = "CANCELLED"
    db.commit()
    db.refresh(rec)
    return rec


def list_remediations(db: Session, limit: int = 50) -> list[DockerRemediationRecord]:
    return (
        db.execute(select(DockerRemediationRecord).order_by(desc(DockerRemediationRecord.created_at)).limit(limit))
        .scalars()
        .all()
    )
