"""Lightweight sample telemetry service for SentinelOps v0.4.0 local observability."""

from __future__ import annotations

import os
import time

from fastapi import FastAPI, HTTPException, Response
from opentelemetry import metrics
from opentelemetry.exporter.otlp.proto.http.metric_exporter import OTLPMetricExporter
from opentelemetry.sdk.metrics import MeterProvider
from opentelemetry.sdk.metrics.export import PeriodicExportingMetricReader
from opentelemetry.sdk.resources import Resource
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

app = FastAPI(title="SentinelOps Sample Telemetry Service", version="0.4.0")

# Prometheus metrics
REQUEST_COUNT = Counter(
    "sample_requests_total",
    "Total HTTP requests handled by sample service",
    ["endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "sample_request_latency_seconds",
    "Request latency in seconds",
    ["endpoint"],
)
ERROR_COUNT = Counter(
    "sample_errors_total",
    "Total HTTP errors in sample service",
    ["endpoint"],
)

# OpenTelemetry OTLP metrics
_otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT", "").strip()
_otel_req_counter = None
if _otlp_endpoint:
    resource = Resource.create({"service.name": "sentinelops-sample-service"})
    reader = PeriodicExportingMetricReader(
        OTLPMetricExporter(endpoint=f"{_otlp_endpoint.rstrip('/')}/v1/metrics"),
        export_interval_millis=5000,
    )
    provider = MeterProvider(resource=resource, metric_readers=[reader])
    metrics.set_meter_provider(provider)
    meter = metrics.get_meter("sentinelops.sample")
    _otel_req_counter = meter.create_counter(
        "sample_otel_requests",
        description="Requests recorded via OpenTelemetry OTLP",
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "sample-telemetry-service"}


@app.get("/work")
def work(delay_ms: int = 10, fail: bool = False) -> dict[str, object]:
    start = time.perf_counter()
    bounded_delay = max(0, min(delay_ms, 2000))
    if bounded_delay > 0:
        time.sleep(bounded_delay / 1000.0)

    elapsed = time.perf_counter() - start
    REQUEST_LATENCY.labels(endpoint="/work").observe(elapsed)

    if fail:
        REQUEST_COUNT.labels(endpoint="/work", status="500").inc()
        ERROR_COUNT.labels(endpoint="/work").inc()
        if _otel_req_counter is not None:
            _otel_req_counter.add(1, {"endpoint": "/work", "status": "500"})
        raise HTTPException(status_code=500, detail="Simulated sample service error")

    REQUEST_COUNT.labels(endpoint="/work", status="200").inc()
    if _otel_req_counter is not None:
        _otel_req_counter.add(1, {"endpoint": "/work", "status": "200"})

    return {
        "status": "ok",
        "elapsed_ms": round(elapsed * 1000.0, 2),
    }


@app.get("/metrics")
def metrics_endpoint() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
