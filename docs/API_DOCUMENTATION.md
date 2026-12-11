# SentinelOps — FastAPI Backend Documentation

## 1. Startup Command

```powershell
uvicorn src.api.main:app --reload
```

Swagger UI is available at `http://127.0.0.1:8000/docs`.

## 2. Database Schema (`data/sentinelops.db`)

- **`incidents`**: `incident_id` (PK), `timestamp`, `severity`, `detected_anomaly`, `affected_metrics_json`, `predicted_incident_type`, `detection_confidence`, `status`, `created_at`.
- **`investigations`**: `investigation_id` (PK), `incident_id` (FK), `summary`, `report_json`, `confidence`, `investigation_status`, `created_at`.
- **`remediations`**: `action_id` (PK), `investigation_id` (FK), `incident_id` (FK), `action`, `reason`, `expected_effect`, `risk_level`, `requires_human_approval`, `approval_status`, `updated_at`.

## 3. REST API Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/health` | Backend, SQLite, dataset, ML model, and agent availability |
| `GET` | `/api/health/live` | Liveness probe |
| `GET` | `/api/health/ready` | Readiness probe (verifies SQLite) |
| `GET` | `/metrics` | Prometheus text-format metrics |
| `POST` | `/api/predict` | Live ML anomaly detection & incident classification |
| `GET` | `/api/telemetry` | Recent telemetry records (`?limit=100`) |
| `GET` | `/api/incidents` | List incidents (`?severity=...&status=...&limit=100&offset=0`) |
| `POST` | `/api/incidents` | Create & persist a validated incident |
| `GET` | `/api/incidents/{incident_id}` | Retrieve one incident |
| `POST` | `/api/incidents/{incident_id}/investigate` | Run `InvestigationEngine` and persist report |
| `GET` | `/api/investigations` | List previous investigations |
| `GET` | `/api/investigations/{investigation_id}` | Retrieve full investigation report |
| `GET` | `/api/remediation` | List remediation recommendations |
| `POST` | `/api/remediation/{action_id}/approve` | Simulate approval (no OS execution) |
| `POST` | `/api/remediation/{action_id}/reject` | Simulate rejection (no OS execution) |
