"""Telemetry query endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
import pandas as pd

from src.api.dependencies import get_telemetry_df

router = APIRouter(prefix="/api", tags=["Telemetry"])


@router.get("/telemetry", summary="Retrieve recent infrastructure telemetry")
def read_telemetry(
    limit: int = Query(default=100, ge=1, le=5000),
    df: pd.DataFrame = Depends(get_telemetry_df),
) -> dict[str, object]:
    """Return recent telemetry rows or a clear unavailable status."""
    if df.empty:
        return {
            "available": False,
            "message": "Telemetry dataset is not available. Run the Day 1 simulator and processor first.",
            "count": 0,
            "records": [],
        }

    recent = df.tail(limit).copy()
    if "timestamp" in recent.columns:
        recent["timestamp"] = recent["timestamp"].astype(str)

    return {
        "available": True,
        "count": len(recent),
        "records": recent.to_dict(orient="records"),
    }
