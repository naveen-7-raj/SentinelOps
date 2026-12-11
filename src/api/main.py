"""FastAPI application entry point for SentinelOps."""

from __future__ import annotations

from contextlib import asynccontextmanager
import time
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse

from src.api.routes import (
    detection,
    docker_remediation,
    health,
    incidents,
    investigations,
    live_telemetry,
    multi_service,
    predict,
    remediation,
    telemetry,
)
from src.database.connection import init_db
from src.utils.logger import get_logger, request_id_ctx
from src.utils.metrics import metrics_registry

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
app.include_router(predict.router)
app.include_router(multi_service.router)
app.include_router(live_telemetry.router)
app.include_router(detection.router)
app.include_router(docker_remediation.router)


@app.middleware("http")
async def observability_middleware(request: Request, call_next):
    """Propagate X-Request-ID and record request latency/status metrics."""
    req_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:12]
    token = request_id_ctx.set(req_id)
    start = time.perf_counter()
    try:
        response = await call_next(request)
    finally:
        duration = time.perf_counter() - start
        request_id_ctx.reset(token)

    route = request.scope.get("route")
    route_path = getattr(route, "path", request.url.path)
    metrics_registry.record_request(request.method, route_path, response.status_code, duration)
    response.headers["X-Request-ID"] = req_id
    return response


@app.get("/metrics", tags=["Observability"], summary="Prometheus-compatible metrics")
def prometheus_metrics() -> PlainTextResponse:
    """Expose lightweight Prometheus text-format metrics."""
    return PlainTextResponse(
        content=metrics_registry.render_prometheus(),
        media_type="text/plain; version=0.0.4",
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Log internal errors locally without exposing stack traces to API clients."""
    logger.exception("Unhandled error on %s %s: %s", request.method, request.url.path, exc)
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error. Check local server logs for details."},
    )
