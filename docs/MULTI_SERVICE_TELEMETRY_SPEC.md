# SentinelOps v0.3.0 — Multi-Service Telemetry & Fault Specification

## 1. Planned Telemetry Schema
Each row will include `timestamp`, `service_name`, `cpu_usage`, `memory_usage`, `api_latency_ms`, `error_rate`, `request_rate`, `db_connections`, `queue_depth`, `network_latency_ms`, `incident_type`, and `is_anomaly`.

## 2. Planned Fault Scenarios
1. **Database Connection Pool Exhaustion** (`database_service` → cascades to `user_service`, `payment_service`, `api_gateway`).
2. **Payment Service Latency Degradation** (`payment_service` → cascades to `api_gateway`).
3. **Authentication Service Failure** (`auth_service` → cascades to `api_gateway`).
4. **API Gateway Overload** (`api_gateway` isolated saturation).
5. **Memory Leak** (isolated service ramp + restart).
6. **Notification Queue Backlog** (`notification_service` `queue_depth` surge).
