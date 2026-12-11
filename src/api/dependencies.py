"""FastAPI dependency injection providers for SentinelOps."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import pandas as pd

from src.agent.investigation_engine import InvestigationEngine

TELEMETRY_PATH = Path("data/processed/telemetry_dataset.csv")
RAW_TELEMETRY_PATH = Path("data/raw/system_telemetry.csv")
MODELS_DIR = Path("models")


def get_telemetry_path() -> Path | None:
    """Return the path to available telemetry CSV, or None if unavailable."""
    if TELEMETRY_PATH.exists():
        return TELEMETRY_PATH
    if RAW_TELEMETRY_PATH.exists():
        return RAW_TELEMETRY_PATH
    return None


@lru_cache(maxsize=2)
def _read_telemetry_cached(path_str: str, mtime_ns: int) -> pd.DataFrame:
    df = pd.read_csv(path_str)
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


def get_telemetry_df() -> pd.DataFrame:
    """Load available telemetry DataFrame (cached by file mtime), or return empty."""
    path = get_telemetry_path()
    if path is None:
        return pd.DataFrame()
    return _read_telemetry_cached(str(path), path.stat().st_mtime_ns).copy()


def get_ml_models_status() -> dict[str, bool]:
    """Check whether trained ML artifacts exist on disk."""
    return {
        "isolation_forest": (MODELS_DIR / "isolation_forest.joblib").exists(),
        "random_forest": (MODELS_DIR / "random_forest.joblib").exists(),
        "xgboost_classifier": (MODELS_DIR / "xgboost_classifier.joblib").exists(),
    }


def get_investigation_engine() -> InvestigationEngine:
    """Provide an InvestigationEngine instance."""
    return InvestigationEngine(window_minutes=30)
