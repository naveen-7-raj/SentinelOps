# SentinelOps — Engineering Decisions

- **Why FastAPI**: Native Pydantic v2 validation, automatic OpenAPI/Swagger (`/docs`), and lightweight async middleware for `X-Request-ID` and `/metrics`.
- **Why SQLite + SQLAlchemy 2.0**: Zero-configuration local persistence (`data/sentinelops.db`) with parameterized ORM queries and transaction rollback on errors.
- **Why Streamlit**: Rapid, modular Python UI (`src/dashboard/components/`) without requiring a separate Node.js frontend build.
- **Why Isolation Forest + Random Forest + XGBoost (`hist`)**: CPU-only execution within 16 GB RAM, interpretable feature importance, and zero paid LLM/GPU dependencies.
- **Why Deterministic Investigation Logic**: Guarantees reproducible, evidence-grounded hypotheses with explicit `insufficient_evidence` fallback and zero hallucination risk.
- **Why Simulated HITL Remediation**: Enforces `requires_human_approval=True` and state-transition guards without risking accidental OS modifications.
