# SentinelOps v0.4.0 — Controlled Docker Infrastructure Remediation

## 1. Security & Policy Model
- **Allowlisted Service:** `sample-telemetry-service` → `sentinelops-sample-service`
- **Allowlisted Action:** `restart_container` (via Docker Python SDK `container.restart()`, never shell strings).
- **Mandatory Human Approval:** Lifecycle `PENDING_APPROVAL → APPROVED → EXECUTING → SUCCEEDED / FAILED`, plus `REJECTED`, `EXPIRED`, and `CANCELLED`.
- **Trust Boundary:** Single-user local demonstration; not exposed publicly.

## 2. API Routes (`/api/remediation/docker/*`)
- `GET /health`, `GET /containers`, `GET /recommendations`
- `POST /request`, `POST /{id}/approve`, `POST /{id}/reject`, `POST /{id}/cancel`, `GET /{id}/status`

## 3. Recovery Verification
After `container.restart()`, `verify_sample_service_recovery()` probes `http://127.0.0.1:8081/health` (HTTP 200) before marking `recovery_verified = True` and `approval_status = "SUCCEEDED"`.
