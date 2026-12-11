"""Dependency-aware multi-service investigation engine for SentinelOps v0.3.0."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import joblib
import pandas as pd
from pydantic import BaseModel, Field

from src.models.multi_service_features import (
    ALL_MULTI_SERVICE_FEATURES,
    build_multi_service_features,
)
from src.simulation.service_topology import ServiceTopology


class ServiceRootCauseCandidate(BaseModel):
    """Candidate root-cause service with transparent heuristic score."""

    service_name: str
    hypothesis: str
    supporting_evidence: list[str] = Field(default_factory=list)
    contradicting_evidence: list[str] = Field(default_factory=list)
    score: float = Field(..., ge=0.0, le=1.0)
    score_explanation: str


class MultiServiceInvestigationResult(BaseModel):
    """Structured output of a multi-service dependency-aware investigation."""

    incident_id: str
    primary_root_cause_service: Optional[str] = None
    affected_services: list[str] = Field(default_factory=list)
    cascading_failure_detected: bool = False
    propagation_chain: list[str] = Field(default_factory=list)
    candidate_root_causes: list[ServiceRootCauseCandidate] = Field(default_factory=list)
    supporting_evidence: list[str] = Field(default_factory=list)
    contradicting_evidence: list[str] = Field(default_factory=list)
    ml_predictions: dict[str, Any] = Field(default_factory=dict)
    investigation_confidence: float = Field(..., ge=0.0, le=1.0)
    insufficient_evidence: bool = False
    investigation_summary: str


def _try_load_ms_model(models_dir: Path) -> Optional[dict[str, Any]]:
    path = models_dir / "multi_service_classifier.joblib"
    if not path.exists():
        return None
    try:
        return joblib.load(path)
    except Exception:
        return None


class MultiServiceInvestigator:
    """Investigates incidents across interconnected services using ServiceTopology."""

    def __init__(
        self,
        topology: ServiceTopology | None = None,
        models_dir: str | Path = "models/multi_service",
        window_minutes: int = 30,
    ) -> None:
        self.topology = topology or ServiceTopology()
        self.models_dir = Path(models_dir)
        self.window_minutes = window_minutes

    def investigate(
        self,
        incident_id: str,
        incident_time: datetime,
        telemetry_df: pd.DataFrame,
    ) -> MultiServiceInvestigationResult:
        """Analyze multi-service telemetry window and rank candidate root-cause services."""
        if telemetry_df.empty or "timestamp" not in telemetry_df.columns or "service_name" not in telemetry_df.columns:
            return MultiServiceInvestigationResult(
                incident_id=incident_id,
                insufficient_evidence=True,
                investigation_confidence=0.0,
                investigation_summary=f"Insufficient multi-service telemetry for {incident_id}.",
            )

        ts = pd.to_datetime(telemetry_df["timestamp"])
        end_ts = pd.Timestamp(incident_time)
        start_ts = end_ts - pd.Timedelta(minutes=self.window_minutes)
        win_df = telemetry_df.loc[(ts >= start_ts) & (ts <= end_ts)].copy()
        if win_df.empty:
            return MultiServiceInvestigationResult(
                incident_id=incident_id,
                insufficient_evidence=True,
                investigation_confidence=0.0,
                investigation_summary=f"No telemetry observations in window for {incident_id}.",
            )

        # Identify abnormal services
        abnormal_mask = (
            (win_df["error_rate"] >= 5.0)
            | (win_df["api_latency_ms"] >= 200.0)
            | (win_df["db_connections"] >= 300.0)
            | (win_df["queue_depth"] >= 250.0)
        )
        anom_df = win_df.loc[abnormal_mask]
        if anom_df.empty:
            return MultiServiceInvestigationResult(
                incident_id=incident_id,
                insufficient_evidence=True,
                investigation_confidence=0.0,
                investigation_summary=f"No abnormal service signals detected in window for {incident_id}.",
            )

        first_anom_time = anom_df.groupby("service_name")["timestamp"].min().to_dict()
        affected_services = sorted(first_anom_time.keys(), key=lambda s: first_anom_time[s])

        # Optional ML prediction on window
        ml_preds: dict[str, Any] = {}
        bundle = _try_load_ms_model(self.models_dir)
        if bundle is not None:
            feat_df = build_multi_service_features(win_df, topology=self.topology)
            X = bundle["scaler"].transform(bundle["imputer"].transform(feat_df[list(ALL_MULTI_SERVICE_FEATURES)]))
            preds = bundle["label_encoder"].inverse_transform(bundle["model"].predict(X))
            feat_df["ml_pred"] = preds
            non_normal = feat_df[feat_df["ml_pred"] != "normal"]
            if not non_normal.empty:
                ml_preds = non_normal.groupby("service_name")["ml_pred"].agg(lambda s: s.mode().iloc[0]).to_dict()

        candidates: list[ServiceRootCauseCandidate] = []
        earliest_ts = min(first_anom_time.values())

        for svc in affected_services:
            svc_df = anom_df[anom_df["service_name"] == svc]
            sup: list[str] = [
                f"{svc} first abnormal at {first_anom_time[svc]}",
                f"Peak latency={svc_df['api_latency_ms'].max():.1f}ms, error_rate={svc_df['error_rate'].max():.2f}%",
            ]
            con: list[str] = []

            # Dependency check: does this service have an abnormal downstream dependency?
            abnormal_downstream = [
                d for d in self.topology.get_downstream(svc) if d in first_anom_time
            ]
            score = 0.4
            if first_anom_time[svc] == earliest_ts:
                score += 0.3
                sup.append("Earliest abnormal service in window")
            if not abnormal_downstream:
                score += 0.25
                sup.append("No abnormal downstream dependencies (leaf/root candidate)")
            else:
                score -= 0.15
                con.append(f"Downstream dependencies also abnormal: {abnormal_downstream}")

            if svc in ml_preds:
                sup.append(f"ML classifier predicted '{ml_preds[svc]}'")

            score = round(max(0.05, min(0.95, score)), 2)
            candidates.append(
                ServiceRootCauseCandidate(
                    service_name=svc,
                    hypothesis=ml_preds.get(svc, "service_degradation"),
                    supporting_evidence=sup,
                    contradicting_evidence=con,
                    score=score,
                    score_explanation="Heuristic score from temporal precedence and dependency direction.",
                )
            )

        candidates.sort(key=lambda c: c.score, reverse=True)
        top = candidates[0]
        cascading = len(affected_services) > 1

        return MultiServiceInvestigationResult(
            incident_id=incident_id,
            primary_root_cause_service=top.service_name,
            affected_services=affected_services,
            cascading_failure_detected=cascading,
            propagation_chain=affected_services,
            candidate_root_causes=candidates,
            supporting_evidence=top.supporting_evidence,
            contradicting_evidence=top.contradicting_evidence,
            ml_predictions=ml_preds,
            investigation_confidence=top.score,
            insufficient_evidence=False,
            investigation_summary=(
                f"Primary root-cause candidate: {top.service_name} "
                f"(heuristic_score={top.score:.2f}, cascading={cascading})."
            ),
        )
