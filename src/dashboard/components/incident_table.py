"""Incident management table and filtering controls."""

from __future__ import annotations

from typing import Any, Optional

import pandas as pd
import streamlit as st


def filter_incidents(
    incidents: list[dict[str, Any]],
    severity: str = "All",
    status: str = "All",
    incident_type: str = "All",
) -> list[dict[str, Any]]:
    """Filter incident records by severity, status, and predicted_incident_type."""
    filtered = incidents
    if severity != "All":
        filtered = [i for i in filtered if i.get("severity") == severity]
    if status != "All":
        filtered = [i for i in filtered if i.get("status") == status]
    if incident_type != "All":
        filtered = [
            i for i in filtered if (i.get("predicted_incident_type") or "unknown") == incident_type
        ]
    return filtered


def render_incident_table(incidents: list[dict[str, Any]]) -> Optional[dict[str, Any]]:
    """Render filterable incident table and return the selected incident."""
    if not incidents:
        st.info("No incidents recorded in the database.")
        return None

    severities = ["All"] + sorted({str(i.get("severity", "")) for i in incidents})
    statuses = ["All"] + sorted({str(i.get("status", "")) for i in incidents})
    inc_types = ["All"] + sorted(
        {str(i.get("predicted_incident_type") or "unknown") for i in incidents}
    )

    f1, f2, f3 = st.columns(3)
    sel_sev = f1.selectbox("Filter by Severity", severities)
    sel_stat = f2.selectbox("Filter by Status", statuses)
    sel_type = f3.selectbox("Filter by Incident Type", inc_types)

    filtered = filter_incidents(incidents, sel_sev, sel_stat, sel_type)
    if not filtered:
        st.warning("No incidents match the selected filters.")
        return None

    df = pd.DataFrame(filtered)
    display_cols = [
        c
        for c in (
            "incident_id",
            "timestamp",
            "severity",
            "predicted_incident_type",
            "status",
            "detected_anomaly",
            "detection_confidence",
        )
        if c in df.columns
    ]
    st.dataframe(df[display_cols], use_container_width=True, hide_index=True)

    ids = [str(i["incident_id"]) for i in filtered]
    selected_id = st.selectbox("Inspect Incident Details", ids)
    selected = next((i for i in filtered if str(i["incident_id"]) == selected_id), None)
    if selected:
        with st.expander("Selected Incident Details", expanded=True):
            st.json(selected)
    return selected
