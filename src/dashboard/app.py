"""SentinelOps — Autonomous AI Incident Investigator Streamlit Dashboard."""

from __future__ import annotations

from datetime import datetime, timezone

import streamlit as st

from src.dashboard.api_client import SentinelOpsClient
from src.dashboard.components.incident_table import render_incident_table
from src.dashboard.components.investigation_view import render_investigation_view
from src.dashboard.components.live_monitoring_view import render_live_monitoring_view
from src.dashboard.components.metric_cards import render_overview
from src.dashboard.components.multi_service_view import render_multi_service_view
from src.dashboard.components.remediation_panel import render_remediation_panel
from src.dashboard.components.sidebar import render_sidebar
from src.dashboard.components.telemetry_charts import render_telemetry_charts
from src.dashboard.theme import inject_enterprise_theme, render_page_header

st.set_page_config(
    page_title="SENTINELOPS | Autonomous AI Incident Investigator",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_enterprise_theme()

PAGE_META: dict[str, tuple[str, str]] = {
    "Overview": ("Operations Overview", "Real-time system health, incident activity, and operational KPIs"),
    "Telemetry": ("Infrastructure Telemetry", "Time-series metrics with anomaly highlighting and service filtering"),
    "Live Monitoring": ("Live Telemetry Monitoring", "Real-time Prometheus & OpenTelemetry metrics from local containers"),
    "Incidents": ("Incident Management", "Track, filter, create, and inspect simulated incidents"),
    "Investigation": ("AI Incident Investigation", "Evidence-driven root-cause analysis and candidate hypotheses"),
    "Remediation": ("Human-in-the-Loop Remediation", "Simulated remediation proposals requiring explicit human approval"),
    "Multi-Service": ("Multi-Service Monitoring", "Six-service dependency topology, health cards, and fault propagation"),
}


def main() -> None:
    backend_state = st.session_state.get("backend_online")
    page, base_url, refresh = render_sidebar(backend_online=backend_state)
    if refresh:
        st.rerun()

    client = SentinelOpsClient(base_url=base_url)

    with st.spinner("Connecting to SentinelOps backend..."):
        health_resp = client.get_health()

    backend_ok = health_resp.ok and health_resp.data.get("status") == "ok"
    st.session_state["backend_online"] = backend_ok
    now_utc = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
    title, desc = PAGE_META.get(page, ("SentinelOps", "Autonomous AI Incident Investigator"))
    render_page_header(title=title, description=desc, backend_online=backend_ok, last_updated=now_utc)

    if not health_resp.ok:
        st.error(health_resp.error or "Backend unavailable. Start the SentinelOps API server.")

    if page == "Overview":
        inc_resp = client.get_incidents()
        inv_resp = client.get_investigations()
        rem_resp = client.get_remediations()
        tel_resp = client.get_telemetry(limit=150)
        ms_resp = client.get_multi_service_topology()
        lh_resp = client.get_live_telemetry_health()
        dh_resp = client.get_docker_remediation_health()
        services_count = len(ms_resp.data.get("services", [])) if (ms_resp.ok and isinstance(ms_resp.data, dict)) else None
        tel_records = tel_resp.data.get("records", []) if (tel_resp.ok and isinstance(tel_resp.data, dict)) else None
        render_overview(
            health=health_resp.data if health_resp.ok else None,
            incidents=inc_resp.data if inc_resp.ok else None,
            investigations=inv_resp.data if inv_resp.ok else None,
            remediations=rem_resp.data if rem_resp.ok else None,
            telemetry=tel_records,
            services_monitored=services_count,
            live_health=lh_resp.data if lh_resp.ok else None,
            docker_health=dh_resp.data if dh_resp.ok else None,
        )
    elif page == "Telemetry":
        tel_resp = client.get_telemetry(limit=300)
        if not tel_resp.ok:
            st.error(tel_resp.error or "Unable to fetch telemetry.")
        else:
            render_telemetry_charts(tel_resp.data)
    elif page == "Live Monitoring":
        render_live_monitoring_view(client)
    elif page == "Incidents":
        inc_resp = client.get_incidents()
        if not inc_resp.ok:
            st.error(inc_resp.error or "Unable to fetch incidents.")
        else:
            render_incident_table(inc_resp.data, client=client)
    elif page == "Investigation":
        inc_resp = client.get_incidents()
        if not inc_resp.ok:
            st.error(inc_resp.error or "Unable to fetch incidents.")
        else:
            render_investigation_view(client, inc_resp.data)
    elif page == "Remediation":
        rem_resp = client.get_remediations()
        if not rem_resp.ok:
            st.error(rem_resp.error or "Unable to fetch remediation recommendations.")
        else:
            render_remediation_panel(client, rem_resp.data)
    elif page == "Multi-Service":
        render_multi_service_view(client)


if __name__ == "__main__":
    main()
