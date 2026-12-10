"""Environment validation script for SentinelOps."""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

REQUIRED_MODULES: tuple[str, ...] = (
    "numpy",
    "pandas",
    "sklearn",
    "xgboost",
    "fastapi",
    "sqlalchemy",
    "pydantic",
    "streamlit",
    "requests",
    "joblib",
    "pytest",
)

REQUIRED_FILES: tuple[str, ...] = (
    "requirements.txt",
    "src/simulation/incident_simulator.py",
    "src/preprocessing/data_processor.py",
    "src/preprocessing/feature_engineering.py",
    "src/models/train_models.py",
    "src/agent/investigation_engine.py",
    "src/api/main.py",
    "src/dashboard/app.py",
    "src/utils/config.py",
)

OPTIONAL_ARTIFACTS: tuple[str, ...] = (
    "data/raw/system_telemetry.csv",
    "data/processed/telemetry_dataset.csv",
    "data/processed/train.csv",
    "models/isolation_forest.joblib",
    "models/random_forest.joblib",
    "models/xgboost_classifier.joblib",
)


def main() -> int:
    print(f"Python version: {sys.version}")
    missing_deps: list[str] = []
    for mod in REQUIRED_MODULES:
        try:
            importlib.import_module(mod)
        except ImportError:
            missing_deps.append(mod)

    missing_files = [f for f in REQUIRED_FILES if not Path(f).exists()]
    missing_optional = [a for a in OPTIONAL_ARTIFACTS if not Path(a).exists()]

    print(f"Missing required dependencies: {missing_deps or 'None'}")
    print(f"Missing required source files: {missing_files or 'None'}")
    print(f"Missing optional generated artifacts: {missing_optional or 'None'}")

    if missing_deps or missing_files:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
