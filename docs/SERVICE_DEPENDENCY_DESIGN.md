# SentinelOps v0.3.0 — Service Dependency Design

Implemented in `src/simulation/service_topology.py`:
- **`ServiceTopology`**: Frozen dataclass holding `services` and `dependencies` (DAG).
- **Validation**: `validate()` enforces known service names and cycle-free edges via DFS.
- **Traversal**: `get_downstream(service)` and `get_upstream(service)` enable graph-based fault propagation and root-cause tracing without hardcoding service names.
