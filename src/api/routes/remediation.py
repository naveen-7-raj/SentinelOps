"""Human-approved simulated remediation endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.database import repository
from src.database.connection import get_db

router = APIRouter(prefix="/api", tags=["Remediation"])


def _serialize_remediation(record) -> dict[str, object]:
    return {
        "action_id": record.action_id,
        "investigation_id": record.investigation_id,
        "incident_id": record.incident_id,
        "action": record.action,
        "reason": record.reason,
        "expected_effect": record.expected_effect,
        "risk_level": record.risk_level,
        "requires_human_approval": record.requires_human_approval,
        "approval_status": record.approval_status,
        "updated_at": record.updated_at.isoformat(),
    }


@router.get("/remediation", summary="List remediation recommendations")
def list_remediations(db: Session = Depends(get_db)) -> list[dict[str, object]]:
    """List all persisted remediation recommendations and their approval states."""
    return [_serialize_remediation(r) for r in repository.list_remediations(db)]


@router.post("/remediation/{action_id}/approve", summary="Simulate approval of a remediation action")
def approve_remediation(
    action_id: str,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Update simulated approval status to 'approved'. Does not execute OS commands."""
    try:
        record = repository.update_remediation_decision(db, action_id, "approved")
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _serialize_remediation(record)


@router.post("/remediation/{action_id}/reject", summary="Simulate rejection of a remediation action")
def reject_remediation(
    action_id: str,
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """Update simulated approval status to 'rejected'. Does not execute OS commands."""
    try:
        record = repository.update_remediation_decision(db, action_id, "rejected")
    except LookupError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _serialize_remediation(record)
