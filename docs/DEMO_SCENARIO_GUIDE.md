# SentinelOps — Demo Scenario Guide

All 5 scenarios below are implemented in `src/simulation/incident_simulator.py` and `src/agent/root_cause_analyzer.py`:

1. **`cpu_spike`**: High `cpu_usage` (85–99%) + moderate `api_latency_ms` → `CPU Resource Saturation` → Inspect CPU-intensive processes.
2. **`memory_leak`**: Steady `memory_usage` climb (90–98%) followed by restart drop → `Memory Leak or Exhaustion` → Inspect memory allocation and GC logs.
3. **`db_connection_exhaustion`**: `db_connections` near pool limit (500) + `api_latency_ms` spike + `error_rate` → `Database Connection Pool Exhaustion` → Review pool config and query locks.
4. **`api_latency_degradation`**: Pronounced `api_latency_ms` degradation → `API Service Degradation` → Inspect API dependencies and error logs.
5. **`error_rate_spike`**: Sudden HTTP 5xx `error_rate` surge + slight `request_rate` dip → `API Service Degradation` → Inspect recent deployments and logs.
