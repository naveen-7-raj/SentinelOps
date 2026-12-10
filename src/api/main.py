"""FastAPI application entry point for SentinelOps."""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from src.api.routes import health, incidents, investigations, remediation, telemetry
from src.database.connection import init_db
from src.utils.logger import get_logger

logger = get_logger("sentinelops.api")


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize SQLite tables on application startup."""
    logger.info("Starting SentinelOps API and initializing SQLite database.")
    init_db()
    yield
    logger.info("Shutting down SentinelOps API.")


app = FastAPI(
    title="SentinelOps API",
    description=(
        "Autonomous AI Incident Investigation Platform — local backend API for "
        "telemetry, incident persistence, deterministic investigation, and "
        "human-approved simulated remediation."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(health.router)
app.include_router(telemetry.router)
app.include_router(incidents.router)
app.include_router(investigations.router)
app.include_router(remediation.router)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Log internal errors locally without exposing stack traces to API clients."""
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Check local server logs for details."},
    )
