"""Incident management table and filtering controls."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

import pandas as pd
import streamlit as st

from src.dashboard.api_client import SentinelOpsClient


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


def _render_create_incident_form(client: SentinelOpsClient) -> None:
    """Render an interactive form to create a simulated incident via the API."""
    with st.expander("Create Simulated Incident", expanded=False):
        with st.form("create_incident_form"):
            c1, c2 = st.columns(2)
            inc_id = c1.text_input(
                "Incident ID",
                value=f"INC-UI-{datetime.now(timezone.utc).strftime('%H%M%S')}",
            )
            severity = c2.selectbox("Severity", ["low", "medium", "high", "critical"], index=2)

            m1, m2, m3, m4 = st.columns(4)
            cpu = m1.number_input("CPU (%)", min_value=0.0, max_value=100.0, value=92.0)
            mem = m2.number_input("Memory (%)", min_value=0.0, max_value=100.0, value=55.0)
            lat = m3.number_input("Latency (ms)", min_value=1.0, max_value=10000.0, value=320.0)
            err = m4.number_input("Error Rate (%)", min_value=0.0, max_value=100.0, value=2.5)

            use_ml = st.checkbox("Classify with live ML model (POST /api/predict)", value=True)
            submitted = st.form_submit_button("Create Incident", type="primary")

            if submitted:
                predicted_type = None
                confidence = None
                is_anom = True
                if use_ml:
                    pred_resp = client.predict_incident(
                        {
                            "cpu_usage": cpu,
                            "memory_usage": mem,
                            "api_latency_ms": lat,
                            "error_rate": err,
                            "db_connections": 120,
                            "request_rate": 210.0,
                            "disk_usage": 54.0,
                            "network_io": 45.0,
                        }
                    )
                    if pred_resp.ok and isinstance(pred_resp.data, dict):
                        predicted_type = pred_resp.data.get("predicted_incident_type")
                        confidence = pred_resp.data.get("confidence")
                        is_anom = bool(pred_resp.data.get("is_anomaly", True))

                create_resp = client.create_incident(
                    {
                        "incident_id": inc_id.strip(),
                        "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),
                        "severity": severity,
                        "detected_anomaly": is_anom,
                        "affected_metrics": ["cpu_usage", "memory_usage", "api_latency_ms", "error_rate"],
                        "predicted_incident_type": predicted_type,
                        "detection_confidence": confidence,
                    }
                )
                if create_resp.ok:
                    st.success(f"Incident '{inc_id}' created.")
                    st.rerun()
                else:
                    st.error(create_resp.error or "Failed to create incident.")


def render_incident_table(
    incidents: list[dict[str, Any]],
    client: Optional[SentinelOpsClient] = None,
) -> Optional[dict[str, Any]]:
    """Render filterable incident table and return the selected incident."""
    if client is not None:
        _render_create_incident_form(client)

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
