# SentinelOps — Security & Limitations

## Security Controls Implemented
- **No OS Remediation**: Approving/rejecting actions updates SQLite `approval_status` only.
- **Input & DB Safety**: Pydantic v2 regex/range validation, SQLAlchemy 2.0 parameterized queries with `SQLAlchemyError` rollback, and `redact_sensitive()` log filtering.

## Known Limitations
- **Local Single-User Scope**: No built-in API authentication, TLS, or rate-limiting.
- **Synthetic Data**: Single-service and multi-service telemetry are simulated; metrics do not represent production generalization.
