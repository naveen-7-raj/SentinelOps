"""Real-time statistical anomaly detector with ML schema compatibility check."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.database.models import IncidentRecord
from src.detection.live_features import extract_service_live_features

REQUIRED_ML_FEATURES = 18
AVAILABLE_LIVE_SIGNALS = ("sample_requests_total", "sample_errors_total", "sample_request_latency_seconds", "up")


def check_ml_model_compatibility() -> dict[str, Any]:
    """Honest compatibility assessment between 18-feature ML models and 4-signal live HTTP telemetry."""
    return {
        "ml_compatible": False,
        "required_features": REQUIRED_ML_FEATURES,
        "available_live_signals": list(AVAILABLE_LIVE_SIGNALS),
        "reason": (
            "Existing IsolationForest/RandomForest/XGBoost models require 18 infrastructure features "
            "(cpu_usage, memory_usage, disk_usage, network_io, db_connections, etc.) not measured "
            "by the live HTTP sample service. Using statistical rolling-baseline detection instead."
        ),
        "active_method": "statistical_anomaly_detection",
    }


def evaluate_live_anomalies(
    db: Session,
    service_name: str = "sample-telemetry-service",
    min_observations: int = 3,
    latency_threshold_ms: float = 100.0,
    error_rate_threshold: float = 0.20,
) -> dict[str, Any]:
    """Evaluate live features, detect anomalies, and create/resolve deduplicated incidents."""
    features = extract_service_live_features(db, service_name=service_name)
    obs = features["observation_count"]

    if obs < min_observations:
        return {
            "status": "insufficient_telemetry",
            "detection_method": "statistical_anomaly_detection",
            "anomaly_detected": False,
            "features": features,
            "incident_id": None,
        }

    lat_ms = features["latest_latency_ms"]
    base_lat = features["baseline_mean_latency_ms"]
    std_lat = features["baseline_std_latency_ms"]
    err_rate = features["latest_error_rate"]

    lat_limit = max(base_lat + 2.5 * std_lat, latency_threshold_ms)
    err_limit = max(features["baseline_mean_error_rate"] + 0.15, error_rate_threshold)

    is_lat_anom = lat_ms > lat_limit
    is_err_anom = err_rate > err_limit
    anomaly_detected = is_lat_anom or is_err_anom

    incident_type = None
    severity = "low"
    if is_err_anom:
        incident_type = "http_error_spike"
        severity = "critical" if err_rate >= 0.5 else "high"
    elif is_lat_anom:
        incident_type = "latency_spike"
        severity = "high"

    incident_id = None
    if anomaly_detected and incident_type:
        existing = db.execute(
            select(IncidentRecord).where(
                IncidentRecord.predicted_incident_type == incident_type,
                IncidentRecord.status == "open",
            )
        ).scalar_one_or_none()

        if existing is not None:
            incident_id = existing.incident_id
        else:
            incident_id = f"INC-LIVE-{uuid.uuid4().hex[:6].upper()}"
            rec = IncidentRecord(
                incident_id=incident_id,
                timestamp=datetime.now(timezone.utc),
                severity=severity,
                detected_anomaly=True,
                affected_metrics_json=json.dumps(
                    [m for m, flag in [("api_latency_ms", is_lat_anom), ("error_rate", is_err_anom)] if flag]
                ),
                predicted_incident_type=incident_type,
                detection_confidence=0.85,
                status="open",
            )
            db.add(rec)
            db.commit()
    else:
        # Resolve any open live incidents for this service when normal traffic returns
        open_live = db.execute(
            select(IncidentRecord).where(
                IncidentRecord.incident_id.like("INC-LIVE-%"),
                IncidentRecord.status == "open",
            )
        ).scalars().all()
        for inc in open_live:
            inc.status = "resolved"
        if open_live:
            db.commit()

    return {
        "status": "anomaly_detected" if anomaly_detected else "normal",
        "detection_method": "statistical_anomaly_detection",
        "anomaly_detected": anomaly_detected,
        "incident_type": incident_type,
        "severity": severity if anomaly_detected else "none",
        "incident_id": incident_id,
        "features": features,
    }
