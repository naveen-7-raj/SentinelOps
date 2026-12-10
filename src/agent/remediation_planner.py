"""Safe remediation planner with mandatory human-in-the-loop approval."""

from __future__ import annotations

from src.agent.schemas import (
    ApprovalStatus,
    RemediationRecommendation,
    RootCauseHypothesis,
)

_ACTION_CATALOG: dict[str, tuple[str, str, str, str]] = {
    "CPU Resource Saturation": (
        "Inspect CPU-intensive processes and recent workload changes.",
        "High CPU utilization observed in telemetry.",
        "Identifies runaway compute tasks without disrupting running services.",
        "low",
    ),
    "Memory Leak or Exhaustion": (
        "Inspect memory allocation profiles and garbage collection logs.",
        "Rising memory utilization suggests a potential memory leak.",
        "Pinpoints leaking objects before considering a controlled restart.",
        "low",
    ),
    "Database Connection Pool Exhaustion": (
        "Review database connection pool configuration and active query locks.",
        "Database connections approached pool saturation alongside high latency.",
        "Reveals connection leaks or long-running queries.",
        "medium",
    ),
    "API Service Degradation": (
        "Inspect API dependency health, recent deployments, and error logs.",
        "Elevated error rate or API latency degradation detected.",
        "Isolates failing downstream dependencies or regressions.",
        "low",
    ),
}


def plan_remediations(
    hypotheses: list[RootCauseHypothesis],
) -> list[RemediationRecommendation]:
    """Generate safe, read-only remediation recommendations requiring human approval."""
    recommendations: list[RemediationRecommendation] = []
    for idx, hyp in enumerate(hypotheses, start=1):
        entry = _ACTION_CATALOG.get(
            hyp.cause,
            (
                "Perform manual telemetry and log inspection for the affected service.",
                f"Candidate cause: {hyp.cause}",
                "Gathers additional diagnostic context safely.",
                "low",
            ),
        )
        action_text, reason, effect, risk = entry
        recommendations.append(
            RemediationRecommendation(
                action_id=f"ACT-{idx:03d}",
                action=action_text,
                reason=reason,
                expected_effect=effect,
                risk_level=risk,  # type: ignore[arg-type]
                requires_human_approval=True,
                approval_status="pending",
            )
        )
    return recommendations


def update_approval_status(
    recommendation: RemediationRecommendation,
    decision: ApprovalStatus,
) -> RemediationRecommendation:
    """Simulate human-in-the-loop approval or rejection without executing OS commands."""
    if decision not in ("pending", "approved", "rejected"):
        raise ValueError(f"Invalid approval decision: {decision}")
    return recommendation.model_copy(update={"approval_status": decision})
