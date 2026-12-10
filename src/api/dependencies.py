"""FastAPI dependency injection providers for SentinelOps."""

from __future__ import annotations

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


def get_telemetry_df() -> pd.DataFrame:
    """Load available telemetry DataFrame, or return an empty DataFrame."""
    path = get_telemetry_path()
    if path is None:
        return pd.DataFrame()
    df = pd.read_csv(path)
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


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
