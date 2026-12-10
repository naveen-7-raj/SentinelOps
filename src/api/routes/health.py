"""Health check endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from src.api.dependencies import get_ml_models_status, get_telemetry_path
from src.database.connection import check_db_connection, get_db

router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health/live", summary="Liveness probe")
def liveness_check() -> dict[str, str]:
    """Return process liveness status."""
    return {"status": "alive"}


@router.get("/health/ready", summary="Readiness probe")
def readiness_check(db: Session = Depends(get_db)) -> dict[str, object]:
    """Verify database connectivity before serving traffic."""
    db_ok = check_db_connection(db)
    if not db_ok:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is unavailable.",
        )
    return {"status": "ready", "database_available": True}


@router.get("/health", summary="Check backend, database, dataset, ML, and agent availability")
def health_check(db: Session = Depends(get_db)) -> dict[str, object]:
    """Return availability status of all SentinelOps subsystems."""
    db_ok = check_db_connection(db)
    telemetry_path = get_telemetry_path()
    models_status = get_ml_models_status()

    return {
        "status": "ok" if db_ok else "degraded",
        "database_available": db_ok,
        "dataset_available": telemetry_path is not None,
        "dataset_path": str(telemetry_path) if telemetry_path else None,
        "ml_models_available": models_status,
        "any_ml_model_ready": any(models_status.values()),
        "agent_available": True,
    }
