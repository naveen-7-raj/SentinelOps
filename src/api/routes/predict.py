"""Live ML inference endpoint for SentinelOps."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from src.models.model_utils import load_artifact, transform_features
from src.preprocessing.feature_engineering import ALL_MODEL_FEATURES

router = APIRouter(prefix="/api", tags=["Inference"])

MODELS_DIR = Path("models")


class PredictRequest(BaseModel):
    """Telemetry feature payload for live anomaly detection and incident classification."""

    cpu_usage: float = Field(..., ge=0.0, le=100.0)
    memory_usage: float = Field(..., ge=0.0, le=100.0)
    api_latency_ms: float = Field(..., ge=0.0, le=10000.0)
    error_rate: float = Field(..., ge=0.0, le=100.0)
    db_connections: int = Field(..., ge=0, le=500)
    request_rate: float = Field(..., ge=0.0, le=5000.0)
    disk_usage: float = Field(..., ge=0.0, le=100.0)
    network_io: float = Field(..., ge=0.0, le=2000.0)

    # Optional causal rolling/change features (defaulted from raw values if omitted)
    cpu_usage_rolling_mean: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    cpu_usage_rolling_std: Optional[float] = Field(default=0.0, ge=0.0)
    memory_usage_rolling_mean: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    memory_usage_change: Optional[float] = Field(default=0.0)
    api_latency_rolling_mean: Optional[float] = Field(default=None, ge=0.0)
    api_latency_change: Optional[float] = Field(default=0.0)
    error_rate_rolling_mean: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    db_connections_rolling_mean: Optional[float] = Field(default=None, ge=0.0, le=500.0)
    db_connections_change: Optional[float] = Field(default=0.0)
    request_rate_rolling_mean: Optional[float] = Field(default=None, ge=0.0)


@lru_cache(maxsize=1)
def _load_inference_bundles(models_dir_str: str = str(MODELS_DIR)) -> dict[str, Any]:
    """Load Isolation Forest and selected supervised classifier artifacts once."""
    base = Path(models_dir_str)
    meta_path = base / "model_metadata.json"
    if not meta_path.exists():
        raise FileNotFoundError(f"Model metadata not found: {meta_path}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    selected_name = meta.get("selected_supervised_model", "random_forest")

    if_bundle = load_artifact(base / "isolation_forest.joblib")
    clf_bundle = load_artifact(base / f"{selected_name}.joblib")
    feature_cols = meta.get("feature_columns", list(ALL_MODEL_FEATURES))

    return {
        "selected_model": selected_name,
        "feature_columns": feature_cols,
        "if_bundle": if_bundle,
        "clf_bundle": clf_bundle,
    }


def _build_feature_frame(payload: PredictRequest, feature_cols: list[str]) -> pd.DataFrame:
    row = {
        "cpu_usage": payload.cpu_usage,
        "memory_usage": payload.memory_usage,
        "api_latency_ms": payload.api_latency_ms,
        "error_rate": payload.error_rate,
        "db_connections": payload.db_connections,
        "request_rate": payload.request_rate,
        "disk_usage": payload.disk_usage,
        "network_io": payload.network_io,
        "cpu_usage_rolling_mean": (
            payload.cpu_usage_rolling_mean if payload.cpu_usage_rolling_mean is not None else payload.cpu_usage
        ),
        "cpu_usage_rolling_std": payload.cpu_usage_rolling_std or 0.0,
        "memory_usage_rolling_mean": (
            payload.memory_usage_rolling_mean
            if payload.memory_usage_rolling_mean is not None
            else payload.memory_usage
        ),
        "memory_usage_change": payload.memory_usage_change or 0.0,
        "api_latency_rolling_mean": (
            payload.api_latency_rolling_mean
            if payload.api_latency_rolling_mean is not None
            else payload.api_latency_ms
        ),
        "api_latency_change": payload.api_latency_change or 0.0,
        "error_rate_rolling_mean": (
            payload.error_rate_rolling_mean if payload.error_rate_rolling_mean is not None else payload.error_rate
        ),
        "db_connections_rolling_mean": (
            payload.db_connections_rolling_mean
            if payload.db_connections_rolling_mean is not None
            else float(payload.db_connections)
        ),
        "db_connections_change": payload.db_connections_change or 0.0,
        "request_rate_rolling_mean": (
            payload.request_rate_rolling_mean
            if payload.request_rate_rolling_mean is not None
            else payload.request_rate
        ),
    }
    return pd.DataFrame([row])[feature_cols]


@router.post("/predict", summary="Run live ML anomaly detection and incident classification")
def predict_incident(payload: PredictRequest) -> dict[str, Any]:
    """Predict whether telemetry is anomalous and classify incident_type."""
    try:
        bundles = _load_inference_bundles(str(MODELS_DIR))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"ML model artifacts unavailable: {exc}",
        ) from exc

    feature_cols = bundles["feature_columns"]
    X_df = _build_feature_frame(payload, feature_cols)

    if_bundle = bundles["if_bundle"]
    X_if = transform_features(X_df, if_bundle["imputer"], if_bundle["scaler"])
    if_pred = int(if_bundle["model"].predict(X_if)[0])
    is_anomaly = bool(if_pred == -1)

    clf_bundle = bundles["clf_bundle"]
    X_clf = transform_features(X_df, clf_bundle["imputer"], clf_bundle["scaler"])
    clf_model = clf_bundle["model"]
    encoder = clf_bundle["label_encoder"]

    pred_idx = int(clf_model.predict(X_clf)[0])
    predicted_type = str(encoder.inverse_transform([pred_idx])[0])
    probs = clf_model.predict_proba(X_clf)[0]
    confidence = round(float(np.max(probs)), 4)

    importances = getattr(clf_model, "feature_importances_", None)
    top_features: list[dict[str, Any]] = []
    if importances is not None:
        ranked = sorted(
            zip(feature_cols, importances, X_df.iloc[0].tolist()),
            key=lambda item: float(item[1]),
            reverse=True,
        )[:3]
        top_features = [
            {"feature": f, "importance": round(float(imp), 4), "value": round(float(val), 4)}
            for f, imp, val in ranked
        ]

    return {
        "is_anomaly": is_anomaly,
        "predicted_incident_type": predicted_type,
        "confidence": confidence,
        "confidence_note": "uncalibrated_model_score",
        "model_used": bundles["selected_model"],
        "top_contributing_features": top_features,
    }
