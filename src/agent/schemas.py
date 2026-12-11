"""Pydantic data models for SentinelOps incident investigation."""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field, field_validator

SeverityLevel = Literal["low", "medium", "high", "critical"]
ApprovalStatus = Literal["pending", "approved", "rejected"]
InvestigationStatus = Literal["completed", "insufficient_evidence"]
RiskLevel = Literal["low", "medium", "high"]


class Incident(BaseModel):
    """Represents a detected infrastructure incident to investigate."""

    incident_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    timestamp: datetime
    severity: SeverityLevel
    detected_anomaly: bool
    affected_metrics: list[str] = Field(default_factory=list)
    predicted_incident_type: Optional[str] = None
    detection_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class Evidence(BaseModel):
    """Represents a single piece of observed evidence from telemetry or logs."""

    evidence_id: str = Field(..., min_length=1)
    source: str = Field(..., min_length=1)
    observation: str = Field(..., min_length=1)
    timestamp: datetime
    relevance: float = Field(..., ge=0.0, le=1.0)
    related_metric: Optional[str] = None


class RootCauseHypothesis(BaseModel):
    """Represents a candidate root cause with supporting and contradicting evidence."""

    cause: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    supporting_evidence: list[str] = Field(default_factory=list)
    contradicting_evidence: list[str] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    alternative_causes: list[str] = Field(default_factory=list)


class RemediationRecommendation(BaseModel):
    """Represents a safe, human-approved corrective action recommendation."""

    action_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    action: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1)
    expected_effect: str = Field(..., min_length=1)
    risk_level: RiskLevel
    requires_human_approval: bool = True
    approval_status: ApprovalStatus = "pending"

    @field_validator("requires_human_approval")
    @classmethod
    def must_require_human_approval(cls, v: bool) -> bool:
        if not v:
            raise ValueError("All remediation recommendations must require human approval.")
        return v


class InvestigationReport(BaseModel):
    """Structured output of an autonomous incident investigation."""

    incident_id: str = Field(..., min_length=1, max_length=64, pattern=r"^[A-Za-z0-9_-]+$")
    summary: str = Field(..., min_length=1)
    timeline: list[dict[str, str]] = Field(default_factory=list)
    collected_evidence: list[Evidence] = Field(default_factory=list)
    root_cause_hypotheses: list[RootCauseHypothesis] = Field(default_factory=list)
    recommended_actions: list[RemediationRecommendation] = Field(default_factory=list)
    confidence: float = Field(..., ge=0.0, le=1.0)
    investigation_status: InvestigationStatus
