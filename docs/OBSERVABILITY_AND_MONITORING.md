# SentinelOps — Observability and Monitoring

## 1. Structured Logging (`src/utils/logger.py`)
- Format: `%(asctime)s | %(levelname)s | %(name)s | req_id=%(request_id)s | %(message)s`
- **Correlation ID**: `X-Request-ID` header propagated via `contextvars` (`request_id_ctx`).
- **Redaction**: `redact_sensitive()` masks `password`, `secret`, `token`, `api_key`, and `authorization` values.

## 2. Prometheus Metrics (`GET /metrics`)
- `sentinelops_http_requests_total`
- `sentinelops_http_errors_total`
- `sentinelops_slow_requests_total`
- `sentinelops_http_request_duration_seconds_sum`
- `sentinelops_uptime_seconds`
- `sentinelops_http_requests_by_route_total{method,path,status}`

## 3. Health Probes
- `GET /api/health/live` — Liveness probe.
- `GET /api/health/ready` — Readiness probe (verifies SQLite connectivity).
- `GET /api/health` — Full subsystem status (DB, dataset, ML models, agent).
