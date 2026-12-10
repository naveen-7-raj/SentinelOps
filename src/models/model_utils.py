"""Utility functions for loading splits, preventing leakage, and saving artifacts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import LabelEncoder, StandardScaler

EXCLUDED_COLUMNS: tuple[str, ...] = ("timestamp", "incident_type", "is_anomaly")


def load_feature_columns(
    feature_path: str | Path = "data/processed/feature_columns.json",
) -> list[str]:
    """Load ordered list of model input feature names."""
    path = Path(feature_path)
    if not path.exists():
        raise FileNotFoundError(f"Feature columns file not found: {path}")
    cols = json.loads(path.read_text(encoding="utf-8"))
    for forbidden in EXCLUDED_COLUMNS:
        if forbidden in cols:
            raise ValueError(f"Forbidden column '{forbidden}' found in feature_columns.json.")
    return list(cols)


def load_split_data(
    split_path: str | Path,
    feature_columns: list[str],
) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Load a split CSV and strictly separate X, incident_type, and is_anomaly."""
    path = Path(split_path)
    if not path.exists():
        raise FileNotFoundError(f"Split file not found: {path}")
    df = pd.read_csv(path)

    missing = [c for c in feature_columns if c not in df.columns]
    if missing:
        raise ValueError(f"Split {path} is missing expected feature columns: {missing}")

    X = df[feature_columns].copy()
    y_incident = df["incident_type"].astype(str).copy()
    y_anomaly = df["is_anomaly"].astype(int).copy()
    return X, y_incident, y_anomaly


def fit_training_preprocessor(
    X_train: pd.DataFrame,
) -> tuple[SimpleImputer, StandardScaler, np.ndarray]:
    """Fit median imputer and StandardScaler on training features only."""
    imputer = SimpleImputer(strategy="median")
    scaler = StandardScaler()
    X_imp = imputer.fit_transform(X_train)
    X_scaled = scaler.fit_transform(X_imp)
    return imputer, scaler, X_scaled


def transform_features(
    X: pd.DataFrame,
    imputer: SimpleImputer,
    scaler: StandardScaler,
) -> np.ndarray:
    """Transform validation or test features using training-fitted preprocessors."""
    return scaler.transform(imputer.transform(X))


def encode_labels(
    y_train: pd.Series,
    y_val: pd.Series,
    y_test: pd.Series,
) -> tuple[LabelEncoder, np.ndarray, np.ndarray, np.ndarray]:
    """Fit LabelEncoder on training incident_type labels and transform all splits."""
    encoder = LabelEncoder()
    y_train_enc = encoder.fit_transform(y_train)
    y_val_enc = encoder.transform(y_val)
    y_test_enc = encoder.transform(y_test)
    return encoder, y_train_enc, y_val_enc, y_test_enc


def save_artifact(obj: Any, path: str | Path) -> Path:
    """Persist a model or preprocessor artifact using joblib."""
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(obj, out)
    return out


def load_artifact(path: str | Path) -> Any:
    """Load a persisted joblib artifact."""
    in_path = Path(path)
    if not in_path.exists():
        raise FileNotFoundError(f"Artifact not found: {in_path}")
    return joblib.load(in_path)
