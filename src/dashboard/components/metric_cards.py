"""Overview status and KPI metric cards."""

from __future__ import annotations

from typing import Any, Optional

import streamlit as st


def _fmt_bool_status(val: Optional[bool]) -> str:
    if val is None:
        return "Unavailable"
    return "Online" if val else "Unavailable"


def render_overview(
    health: Optional[dict[str, Any]],
    incidents: Optional[list[dict[str, Any]]],
    investigations: Optional[list[dict[str, Any]]],
    remediations: Optional[list[dict[str, Any]]],
) -> None:
    """Render system health indicators and operational KPIs."""
    st.subheader("System & Component Status")
    c1, c2, c3, c4, c5 = st.columns(5)

    backend_ok = health is not None and health.get("status") == "ok"
    c1.metric("Backend", "Online" if backend_ok else "Unavailable")
    c2.metric("Database", _fmt_bool_status(health.get("database_available") if health else None))
    c3.metric("Dataset", _fmt_bool_status(health.get("dataset_available") if health else None))
    c4.metric("ML Models", _fmt_bool_status(health.get("any_ml_model_ready") if health else None))
    c5.metric("Agent", _fmt_bool_status(health.get("agent_available") if health else None))

    st.divider()
    st.subheader("Operational Summary")
    k1, k2, k3, k4 = st.columns(4)

    if incidents is None:
        k1.metric("Total Incidents", "Unavailable")
        k2.metric("Critical Incidents", "Unavailable")
    else:
        k1.metric("Total Incidents", len(incidents))
        critical_count = sum(1 for i in incidents if i.get("severity") == "critical")
        k2.metric("Critical Incidents", critical_count)

    if investigations is None:
        k3.metric("Investigations Completed", "Unavailable")
    else:
        completed = sum(
            1 for inv in investigations if inv.get("investigation_status") == "completed"
        )
        k3.metric("Investigations Completed", completed)

    if remediations is None:
        k4.metric("Pending Approvals", "Unavailable")
    else:
        pending = sum(1 for r in remediations if r.get("approval_status") == "pending")
        k4.metric("Pending Approvals", pending)
