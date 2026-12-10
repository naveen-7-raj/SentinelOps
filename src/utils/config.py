"""Centralized configuration for SentinelOps using environment variables."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Application settings with safe local defaults and Windows-compatible paths."""

    app_name: str = os.getenv("SENTINELOPS_APP_NAME", "SentinelOps")
    data_dir: Path = Path(os.getenv("SENTINELOPS_DATA_DIR", "data"))
    db_path: Path = Path(os.getenv("SENTINELOPS_DB_PATH", "data/sentinelops.db"))
    models_dir: Path = Path(os.getenv("SENTINELOPS_MODELS_DIR", "models"))
    log_level: str = os.getenv("SENTINELOPS_LOG_LEVEL", "INFO").upper()
    api_host: str = os.getenv("SENTINELOPS_API_HOST", "127.0.0.1")
    api_port: int = int(os.getenv("SENTINELOPS_API_PORT", "8000"))
    dashboard_api_url: str = os.getenv("SENTINELOPS_API_URL", "http://127.0.0.1:8000")
    request_timeout: float = float(os.getenv("SENTINELOPS_REQUEST_TIMEOUT", "5.0"))


def get_settings() -> Settings:
    """Return a Settings instance."""
    return Settings()
