"""FastAPI routes for controlled, human-approved Docker remediation."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from src.database.connection import get_db
from src.database.models import DockerRemediationRecord
from src.remediation.docker_client import (
    ALLOWED_SERVICE_CONTAINERS,
    check_docker_health,
    inspect_allowlisted_container,
)
from src.remediation.policy_engine import (
    approve_and_execute_remediation,
    cancel_remediation,
    create_remediation_request,
    list_remediations,
    reject_remediation,
)

router = APIRouter(prefix="/api/remediation/docker", tags=["Docker Remediation"])


class DockerRemediationCreateRequest(BaseModel):
    incident_id: str = Field(min_length=3, max_length=64)
    target_service: str = Field(default="sample-telemetry-service", min_length=1, max_length=64)
    proposed_action: str = Field(default="restart_container", min_length=1, max_length=64)
    reason: str = Field(min_length=5, max_length=500)
    evidence: dict[str, Any] = Field(default_factory=dict)


def _serialize(rec: DockerRemediationRecord) -> dict[str, Any]:
    return {
        "remediation_id": rec.remediation_id,
        "incident_id": rec.incident_id,
        "target_service": rec.target_service,
        "container_name": rec.container_name,
        "container_id": rec.container_id,
        "proposed_action": rec.proposed_action,
        "reason": rec.reason,
        "evidence": json.loads(rec.evidence_json) if rec.evidence_json else {},
        "container_state": rec.container_state,
        "approval_status": rec.approval_status,
        "execution_result": json.loads(rec.execution_result) if rec.execution_result else None,
        "recovery_verified": rec.recovery_verified,
        "created_at": rec.created_at.isoformat() if rec.created_at else None,
        "expires_at": rec.expires_at.isoformat() if rec.expires_at else None,
    }


@router.get("/health", summary="Docker Engine connectivity for remediation")
def docker_remediation_health() -> dict[str, Any]:
    return check_docker_health()


@router.get("/containers", summary="Inspect allowlisted Docker containers")
def docker_remediation_containers() -> dict[str, Any]:
    containers: list[dict[str, Any]] = []
    for svc in ALLOWED_SERVICE_CONTAINERS:
        try:
            containers.append(inspect_allowlisted_container(svc))
        except Exception as exc:
            containers.append({"service_name": svc, "status": "unavailable", "error": str(exc)})
    return {"containers": containers}


@router.get("/recommendations", summary="List Docker remediation requests")
def docker_remediation_list(db: Session = Depends(get_db)) -> dict[str, Any]:
    return {"recommendations": [_serialize(r) for r in list_remediations(db)]}


@router.post("/request", summary="Create a PENDING_APPROVAL Docker remediation request")
def docker_remediation_create(
    body: DockerRemediationCreateRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        rec = create_remediation_request(
            db=db,
            incident_id=body.incident_id,
            target_service=body.target_service,
            proposed_action=body.proposed_action,
            reason=body.reason,
            evidence=body.evidence,
        )
        return _serialize(rec)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Docker inspection failed: {exc}") from exc


@router.post("/{remediation_id}/approve", summary="Explicitly approve and execute Docker remediation")
def docker_remediation_approve(remediation_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return _serialize(approve_and_execute_remediation(db, remediation_id))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{remediation_id}/reject", summary="Reject a pending Docker remediation request")
def docker_remediation_reject(remediation_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return _serialize(reject_remediation(db, remediation_id))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/{remediation_id}/cancel", summary="Cancel a pending Docker remediation request")
def docker_remediation_cancel(remediation_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return _serialize(cancel_remediation(db, remediation_id))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{remediation_id}/status", summary="Get Docker remediation status and audit trail")
def docker_remediation_status(remediation_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    rec = db.get(DockerRemediationRecord, remediation_id)
    if rec is None:
        raise HTTPException(status_code=404, detail="Remediation not found.")
    return _serialize(rec)
