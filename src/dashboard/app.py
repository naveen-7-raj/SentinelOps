"""SentinelOps — Autonomous AI Incident Investigator Streamlit Dashboard."""

from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st

from src.dashboard.api_client import SentinelOpsClient
from src.dashboard.components.incident_table import render_incident_table
from src.dashboard.components.investigation_view import render_investigation_view
from src.dashboard.components.metric_cards import render_overview
from src.dashboard.components.multi_service_view import render_multi_service_view
from src.dashboard.components.remediation_panel import render_remediation_panel
from src.dashboard.components.sidebar import render_sidebar
from src.dashboard.components.telemetry_charts import render_telemetry_charts

st.set_page_config(
    page_title="SENTINELOPS | Autonomous AI Incident Investigator",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Dark cybersecurity AIOps styling
st.markdown(
    """
    <style>
    .stApp { background-color: #0b1120; color: #f8fafc; }
    [data-testid="stSidebar"] { background-color: #111827; border-right: 1px solid #1e293b; }
    [data-testid="stMetric"] {
        background-color: #111827;
        border: 1px solid #1e293b;
        border-left: 3px solid #3b82f6;
        border-radius: 8px;
        padding: 14px 16px;
    }
    .stButton > button[kind="primary"] {
        background-color: #3b82f6;
        border-color: #3b82f6;
        color: #f8fafc;
    }
    h1, h2, h3 { color: #f8fafc; letter-spacing: -0.01em; }
    </style>
    """,
    unsafe_allow_html=True,
)


def main() -> None:
    page, base_url, refresh = render_sidebar()
    if refresh:
        st.rerun()

    client = SentinelOpsClient(base_url=base_url)

    with st.spinner("Connecting to SentinelOps backend..."):
        health_resp = client.get_health()

    h1, h2 = st.columns([3, 1])
    with h1:
        st.title("SENTINELOPS")
        st.caption("Autonomous AI Incident Investigator")
    with h2:
        status_label = "ONLINE" if (health_resp.ok and health_resp.data.get("status") == "ok") else "OFFLINE"
        status_color = "#22c55e" if status_label == "ONLINE" else "#ef4444"
        now_utc = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
        st.markdown(
            f"<div style='text-align:right;padding-top:14px;'>"
            f"<span style='background:{status_color}22;color:{status_color};padding:4px 10px;"
            f"border-radius:12px;font-weight:600;font-size:0.85rem;'>● {status_label}</span>"
            f"<div style='color:#94a3b8;font-size:0.75rem;margin-top:4px;'>Updated {now_utc}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    if not health_resp.ok:
        st.error(health_resp.error or "Backend unavailable. Start the SentinelOps API server.")

    if page == "Overview":
        inc_resp = client.get_incidents()
        inv_resp = client.get_investigations()
        rem_resp = client.get_remediations()
        render_overview(
            health=health_resp.data if health_resp.ok else None,
            incidents=inc_resp.data if inc_resp.ok else None,
            investigations=inv_resp.data if inv_resp.ok else None,
            remediations=rem_resp.data if rem_resp.ok else None,
        )
    elif page == "Telemetry":
        st.subheader("Infrastructure Telemetry")
        tel_resp = client.get_telemetry(limit=300)
        if not tel_resp.ok:
            st.error(tel_resp.error or "Unable to fetch telemetry.")
        else:
            render_telemetry_charts(tel_resp.data)
    elif page == "Incidents":
        st.subheader("Incident Management")
        inc_resp = client.get_incidents()
        if not inc_resp.ok:
            st.error(inc_resp.error or "Unable to fetch incidents.")
        else:
            render_incident_table(inc_resp.data, client=client)
    elif page == "Investigation":
        st.subheader("AI Incident Investigation")
        inc_resp = client.get_incidents()
        if not inc_resp.ok:
            st.error(inc_resp.error or "Unable to fetch incidents.")
        else:
            render_investigation_view(client, inc_resp.data)
    elif page == "Remediation":
        st.subheader("Human-in-the-Loop Remediation Approval")
        rem_resp = client.get_remediations()
        if not rem_resp.ok:
            st.error(rem_resp.error or "Unable to fetch remediation recommendations.")
        else:
            render_remediation_panel(client, rem_resp.data)
    elif page == "Multi-Service":
        render_multi_service_view(client)


if __name__ == "__main__":
    main()
