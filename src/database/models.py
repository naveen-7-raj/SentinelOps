"""SQLAlchemy ORM models for incidents, investigations, and remediations."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.database.connection import Base


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


class IncidentRecord(Base):
    """Persisted infrastructure incident."""

    __tablename__ = "incidents"

    incident_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    severity: Mapped[str] = mapped_column(String(16), nullable=False)
    detected_anomaly: Mapped[bool] = mapped_column(Boolean, nullable=False)
    affected_metrics_json: Mapped[str] = mapped_column(Text, nullable=False, default="[]")
    predicted_incident_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    detection_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)


class InvestigationRecord(Base):
    """Persisted investigation report linked to an incident."""

    __tablename__ = "investigations"

    investigation_id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    incident_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("incidents.incident_id"), nullable=False
    )
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    report_json: Mapped[str] = mapped_column(Text, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    investigation_status: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)


class RemediationRecord(Base):
    """Persisted remediation recommendation with human approval state."""

    __tablename__ = "remediations"

    action_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    investigation_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("investigations.investigation_id"), nullable=False
    )
    incident_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("incidents.incident_id"), nullable=False
    )
    action: Mapped[str] = mapped_column(Text, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    expected_effect: Mapped[str] = mapped_column(Text, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(16), nullable=False)
    requires_human_approval: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    approval_status: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, onupdate=_utc_now
    )


class LiveTelemetryRecord(Base):
    """Persisted live telemetry sample ingested from Prometheus/OpenTelemetry."""

    __tablename__ = "live_telemetry"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    service_name: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    metric_name: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    metric_value: Mapped[float] = mapped_column(Float, nullable=False)
    labels_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    source: Mapped[str] = mapped_column(String(64), nullable=False, default="prometheus")
    data_origin: Mapped[str] = mapped_column(String(32), nullable=False, default="real_measured")
    sample_fingerprint: Mapped[str] = mapped_column(String(128), nullable=False, unique=True, index=True)
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)


class DockerRemediationRecord(Base):
    """Persisted Docker container remediation request and audit trail."""

    __tablename__ = "docker_remediations"

    remediation_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    incident_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    target_service: Mapped[str] = mapped_column(String(64), nullable=False)
    container_name: Mapped[str] = mapped_column(String(64), nullable=False)
    container_id: Mapped[str] = mapped_column(String(128), nullable=False)
    proposed_action: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_json: Mapped[str] = mapped_column(Text, nullable=False, default="{}")
    container_state: Mapped[str] = mapped_column(String(32), nullable=False, default="unknown")
    approval_status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING_APPROVAL")
    execution_result: Mapped[str | None] = mapped_column(Text, nullable=True)
    recovery_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utc_now, onupdate=_utc_now)
