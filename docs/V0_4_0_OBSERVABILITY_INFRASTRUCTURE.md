# SentinelOps v0.4.0 — Local Observability Infrastructure

## 1. Architecture Overview
Phase 36 establishes a lightweight, CPU-friendly local observability stack via `docker-compose.yml` on a dedicated bridge network (`sentinelops-observability`):
- **OpenTelemetry Collector** (`otel/opentelemetry-collector-contrib:0.114.0`): Receives OTLP gRPC (`127.0.0.1:4317`) and OTLP HTTP (`127.0.0.1:4318`), applies `memory_limiter` + `batch` processors, and exports Prometheus metrics on `:8889`.
- **Prometheus** (`prom/prometheus:v2.55.1`): Scrapes itself (`localhost:9090`), `otel-collector:8889`/`8888`, and `sample-service:8081/metrics` every `10s`, storing TSDB data in named volume `prometheus_data` with `24h` retention.
- **Sample Telemetry Service** (`infra/sample_service`): Lightweight FastAPI service (`127.0.0.1:8081`) exposing `/health`, `/work`, and `/metrics`, recording real request counts (`sample_requests_total`), latency (`sample_request_latency_seconds`), and errors (`sample_errors_total`), plus OTLP HTTP metrics.

## 2. Local-Only Security Boundary
- All exposed ports bind strictly to `127.0.0.1` (`9090`, `4317`, `4318`, `8081`).
- No privileged containers; no Docker socket mounts; no embedded credentials.
- Conservative memory/CPU limits (`256m–512m` per container).
