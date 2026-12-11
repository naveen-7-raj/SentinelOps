# SentinelOps v0.4.0 — Live Telemetry Ingestion & FastAPI Integration

## 1. Architecture & Data Flow
1. **Sample Service** (`127.0.0.1:8081`) records real HTTP request counts, latencies, and errors to `/metrics` and OTLP HTTP (`otel-collector:4318`).
2. **Prometheus** (`127.0.0.1:9090`) scrapes `sample-service:8081/metrics`, `otel-collector:8889`, and itself every `10s`.
3. **Live Ingester** (`src/telemetry/live_ingester.py`) queries Prometheus `/api/v1/query`, validates finite values & timestamps, deduplicates via `sample_fingerprint`, and persists `LiveTelemetryRecord` rows to SQLite (`live_telemetry` table) with bounded retention (`max_retention_rows=5000`).
4. **FastAPI** (`src/api/routes/live_telemetry.py`) exposes `/api/live-telemetry/*` endpoints.
5. **Streamlit Dashboard** (`Live Monitoring` page) displays Prometheus readiness, service availability (`real_measured` vs `not_instrumented`), and latest measured samples.

## 2. API Routes
- `GET /api/live-telemetry/health`
- `GET /api/live-telemetry/services`
- `GET /api/live-telemetry/latest`
- `GET /api/live-telemetry/history`
- `POST /api/live-telemetry/collect`
- `GET /api/live-telemetry/metrics`

## 3. Limitations
- Only `sample-telemetry-service` and `prometheus` / `otel-collector` are actively instrumented; the 6 topology services (`api_gateway`, `auth_service`, etc.) honestly report `available: false` (`not_instrumented`).
- Real-time AI incident detection and Docker container remediation are deferred to Phase 38+.
