"""Unit and API tests for controlled Docker remediation."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.database.connection import Base
from src.remediation.policy_engine import (
    approve_and_execute_remediation,
    cancel_remediation,
    create_remediation_request,
    reject_remediation,
)


def _make_db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    return sessionmaker(bind=engine)()


def test_rejects_non_allowlisted_service_and_action() -> None:
    with _make_db() as db:
        with pytest.raises(ValueError, match="not allowlisted"):
            create_remediation_request(db, "INC-1", "prometheus", "restart_container", "bad target")
        with pytest.raises(ValueError, match="not allowlisted"):
            create_remediation_request(db, "INC-1", "sample-telemetry-service", "delete_container", "bad action")


def test_reject_and_expired_cannot_execute() -> None:
    mock_info = {
        "service_name": "sample-telemetry-service",
        "container_name": "sentinelops-sample-service",
        "container_id": "abc123def456",
        "status": "running",
    }
    with _make_db() as db:
        with patch("src.remediation.policy_engine.inspect_allowlisted_container", return_value=mock_info):
            rec = create_remediation_request(db, "INC-1", "sample-telemetry-service", "restart_container", "test")
            reject_remediation(db, rec.remediation_id)
            with pytest.raises(ValueError, match="REJECTED"):
                approve_and_execute_remediation(db, rec.remediation_id)

            rec2 = create_remediation_request(db, "INC-2", "sample-telemetry-service", "restart_container", "test")
            rec2.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
            db.commit()
            with pytest.raises(ValueError, match="expired"):
                approve_and_execute_remediation(db, rec2.remediation_id)


def test_successful_approve_and_recovery() -> None:
    mock_info = {
        "service_name": "sample-telemetry-service",
        "container_name": "sentinelops-sample-service",
        "container_id": "abc123def456",
        "status": "running",
    }
    with _make_db() as db:
        with (
            patch("src.remediation.policy_engine.inspect_allowlisted_container", return_value=mock_info),
            patch("src.remediation.policy_engine.restart_allowlisted_container", return_value={"restarted": True, "status": "running"}),
            patch("src.remediation.policy_engine.verify_sample_service_recovery", return_value=True),
            patch("src.remediation.policy_engine.time.sleep"),
        ):
            rec = create_remediation_request(db, "INC-3", "sample-telemetry-service", "restart_container", "error spike")
            assert rec.approval_status == "PENDING_APPROVAL"
            done = approve_and_execute_remediation(db, rec.remediation_id)
            assert done.approval_status == "SUCCEEDED"
            assert done.recovery_verified is True
            # Idempotent re-approve
            again = approve_and_execute_remediation(db, rec.remediation_id)
            assert again.approval_status == "SUCCEEDED"
