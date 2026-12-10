# SentinelOps — Logging and Error Handling

- **Structured Logging (`src/utils/logger.py`)**: Uses Python `logging` with `%(asctime)s | %(levelname)s | %(name)s | %(message)s`.
- **API Error Handling (`src/api/main.py`)**: Global exception handler logs unexpected errors locally and returns HTTP `500` without exposing stack traces. Known domain errors return `400`, `404`, `409`, or `422`.
