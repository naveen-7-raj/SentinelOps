"""Autonomous incident investigation engine coordinating evidence, RCA, and planning."""

from __future__ import annotations

import time

import pandas as pd

from src.agent.evidence_collector import collect_incident_evidence
from src.agent.remediation_planner import plan_remediations
from src.agent.root_cause_analyzer import analyze_root_causes
from src.agent.schemas import Incident, InvestigationReport
from src.utils.logger import get_logger

logger = get_logger("sentinelops.agent")


class InvestigationEngine:
    """Coordinates deterministic incident investigation workflows."""

    def __init__(self, window_minutes: int = 30) -> None:
        if window_minutes < 1:
            raise ValueError("window_minutes must be at least 1.")
        self.window_minutes = window_minutes

    def investigate(
        self,
        incident: Incident,
        telemetry_df: pd.DataFrame,
    ) -> InvestigationReport:
        """Run end-to-end evidence collection, root cause analysis, and remediation planning."""
        start = time.perf_counter()
        logger.info("investigation_started incident_id=%s", incident.incident_id)

        evidence, stats_by_metric, timeline = collect_incident_evidence(
            incident=incident,
            telemetry_df=telemetry_df,
            window_minutes=self.window_minutes,
        )
        logger.info(
            "evidence_collected incident_id=%s count=%d",
            incident.incident_id,
            len(evidence),
        )

        hypotheses = analyze_root_causes(
            stats_by_metric,
            predicted_incident_type=incident.predicted_incident_type,
            detection_confidence=incident.detection_confidence,
        )
        logger.info(
            "hypotheses_generated incident_id=%s count=%d",
            incident.incident_id,
            len(hypotheses),
        )

        if not evidence or not hypotheses:
            duration_ms = (time.perf_counter() - start) * 1000.0
            logger.info(
                "investigation_insufficient_evidence incident_id=%s duration_ms=%.2f",
                incident.incident_id,
                duration_ms,
            )
            return InvestigationReport(
                incident_id=incident.incident_id,
                summary=(
                    f"Insufficient telemetry evidence to determine root cause for "
                    f"incident {incident.incident_id}."
                ),
                timeline=timeline,
                collected_evidence=evidence,
                root_cause_hypotheses=[],
                recommended_actions=[],
                confidence=0.0,
                investigation_status="insufficient_evidence",
            )

        recommendations = plan_remediations(hypotheses)
        top_confidence = hypotheses[0].confidence
        summary = (
            f"Investigation completed for {incident.incident_id}. "
            f"Top hypothesis: {hypotheses[0].cause} (confidence={top_confidence:.2f}). "
            f"Generated {len(recommendations)} human-approval-gated recommendation(s)."
        )

        return InvestigationReport(
            incident_id=incident.incident_id,
            summary=summary,
            timeline=timeline,
            collected_evidence=evidence,
            root_cause_hypotheses=hypotheses,
            recommended_actions=recommendations,
            confidence=top_confidence,
            investigation_status="completed",
        )
