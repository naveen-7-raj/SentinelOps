"""Multi-service topology, health, telemetry, and investigation endpoints."""

from __future__ import annotations

from datetime import datetime
from functools import lru_cache
from typing import Any, Optional

import pandas as pd
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from src.agent.multi_service_investigator import MultiServiceInvestigator
from src.simulation.multi_service_simulator import generate_multi_service_telemetry
from src.simulation.service_topology import ServiceTopology

router = APIRouter(prefix="/api/multi-service", tags=["Multi-Service"])


@lru_cache(maxsize=1)
def _get_cached_topology() -> ServiceTopology:
    return ServiceTopology()


@lru_cache(maxsize=1)
def _get_cached_multi_service_df() -> pd.DataFrame:
    return generate_multi_service_telemetry(n_steps=600, seed=42)


class MultiServiceInvestigateRequest(BaseModel):
    """Request payload for multi-service root-cause investigation."""

    incident_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    incident_time: datetime
    window_minutes: int = Field(default=30, ge=5, le=120)


@router.get("/topology", summary="Retrieve configured service topology")
def get_topology() -> dict[str, Any]:
    topo = _get_cached_topology()
    return {
        "services": list(topo.services),
        "dependencies": {k: list(v) for k, v in (topo.dependencies or {}).items()},
    }


@router.get("/health", summary="Retrieve latest health status for all services")
def get_multi_service_health() -> list[dict[str, Any]]:
    df = _get_cached_multi_service_df()
    latest_ts = df["timestamp"].max()
    latest = df[df["timestamp"] == latest_ts]

    results: list[dict[str, Any]] = []
    for _, row in latest.iterrows():
        err = float(row["error_rate"])
        lat = float(row["api_latency_ms"])
        if err >= 10.0 or lat >= 500.0:
            health_status = "critical"
        elif err >= 3.0 or lat >= 200.0:
            health_status = "degraded"
        else:
            health_status = "normal"

        results.append(
            {
                "service_name": str(row["service_name"]),
                "status": health_status,
                "cpu_utilization": round(float(row["cpu_utilization"]), 2),
                "memory_utilization": round(float(row["memory_utilization"]), 2),
                "api_latency_ms": round(lat, 2),
                "error_rate": round(err, 2),
                "db_connections": round(float(row["db_connections"]), 1),
                "queue_depth": round(float(row["queue_depth"]), 1),
            }
        )
    return results


@router.get("/telemetry", summary="Retrieve bounded multi-service telemetry")
def get_multi_service_telemetry(
    service_name: Optional[str] = Query(default=None),
    limit: int = Query(default=120, ge=1, le=1000),
) -> dict[str, Any]:
    topo = _get_cached_topology()
    df = _get_cached_multi_service_df()

    if service_name is not None:
        if service_name not in topo.services:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unknown service '{service_name}'.",
            )
        df = df[df["service_name"] == service_name]

    recent = df.tail(limit).copy()
    recent["timestamp"] = recent["timestamp"].astype(str)
    return {"count": len(recent), "records": recent.to_dict(orient="records")}


@router.post("/investigate", summary="Run dependency-aware multi-service investigation")
def investigate_multi_service(payload: MultiServiceInvestigateRequest) -> dict[str, Any]:
    df = _get_cached_multi_service_df()
    investigator = MultiServiceInvestigator(
        topology=_get_cached_topology(),
        window_minutes=payload.window_minutes,
    )
    result = investigator.investigate(
        incident_id=payload.incident_id,
        incident_time=payload.incident_time,
        telemetry_df=df,
    )
    return result.model_dump(mode="json")
