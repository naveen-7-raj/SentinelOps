# SentinelOps — Configuration Guide

Centralized configuration is defined in `src/utils/config.py` (`Settings` / `get_settings()`).

| Environment Variable | Default | Description |
| --- | --- | --- |
| `SENTINELOPS_APP_NAME` | `SentinelOps` | Application display name |
| `SENTINELOPS_DATA_DIR` | `data` | Base data directory |
| `SENTINELOPS_DB_PATH` | `data/sentinelops.db` | SQLite database file path |
| `SENTINELOPS_MODELS_DIR` | `models` | Directory for `.joblib` model artifacts |
| `SENTINELOPS_LOG_LEVEL` | `INFO` | Python logging level |
| `SENTINELOPS_API_HOST` | `127.0.0.1` | FastAPI bind host |
| `SENTINELOPS_API_PORT` | `8000` | FastAPI bind port |
| `SENTINELOPS_API_URL` | `http://127.0.0.1:8000` | Dashboard backend base URL |
| `SENTINELOPS_REQUEST_TIMEOUT` | `5.0` | Dashboard HTTP timeout (seconds) |
