"""Multi-service health, topology, telemetry, and investigation view."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.dashboard.api_client import SentinelOpsClient


def render_multi_service_view(client: SentinelOpsClient) -> None:
    """Render the 6-service health overview, topology, telemetry, and investigation."""
    st.subheader("Multi-Service Health Overview")
    health_resp = client.get_multi_service_health()
    if not health_resp.ok:
        st.error(health_resp.error or "Unable to fetch multi-service health.")
        return

    services = health_resp.data or []
    cols = st.columns(3)
    for idx, svc in enumerate(services):
        with cols[idx % 3]:
            st.metric(
                label=f"{svc['service_name']} ({svc['status'].upper()})",
                value=f"{svc['api_latency_ms']} ms",
                delta=f"Err {svc['error_rate']}% | CPU {svc['cpu_utilization']}%",
            )

    st.divider()
    st.subheader("Service Dependency Topology")
    topo_resp = client.get_multi_service_topology()
    if topo_resp.ok and topo_resp.data:
        deps = topo_resp.data.get("dependencies", {})
        topo_rows = [
            {"Service": s, "Downstream Dependencies": ", ".join(targets) or "None (Leaf)"}
            for s, targets in deps.items()
        ]
        st.dataframe(pd.DataFrame(topo_rows), use_container_width=True, hide_index=True)

    st.divider()
    st.subheader("Cross-Service Telemetry")
    svc_names = [s["service_name"] for s in services]
    if svc_names:
        c1, c2 = st.columns(2)
        sel_svc = c1.selectbox("Service", svc_names)
        sel_metric = c2.selectbox(
            "Metric",
            ["api_latency_ms", "error_rate", "cpu_utilization", "memory_utilization", "db_connections", "queue_depth"],
        )
        tel_resp = client.get_multi_service_telemetry(service_name=sel_svc, limit=120)
        if tel_resp.ok and tel_resp.data.get("records"):
            df_tel = pd.DataFrame(tel_resp.data["records"])
            df_tel["timestamp"] = pd.to_datetime(df_tel["timestamp"])
            df_tel = df_tel.sort_values("timestamp").set_index("timestamp")
            st.line_chart(df_tel[[sel_metric]], height=240)

    st.divider()
    st.subheader("Multi-Service Root-Cause Investigation")
    if st.button("Investigate Latest Fault Window", type="primary"):
        # Investigate around step 80 (db_connection_exhaustion in default 600-step run)
        resp = client.investigate_multi_service(
            incident_id="INC-MS-UI-01",
            incident_time="2026-01-01T01:40:00",
            window_minutes=30,
        )
        if not resp.ok:
            st.error(resp.error or "Multi-service investigation failed.")
        else:
            st.session_state["ms_investigation"] = resp.data

    ms_inv = st.session_state.get("ms_investigation")
    if ms_inv:
        st.write(ms_inv.get("investigation_summary", ""))
        st.markdown(
            f"**Primary Root Cause:** `{ms_inv.get('primary_root_cause_service')}` | "
            f"**Cascading:** `{ms_inv.get('cascading_failure_detected')}` | "
            f"**Propagation Chain:** `{' -> '.join(ms_inv.get('propagation_chain', []))}`"
        )
        for cand in ms_inv.get("candidate_root_causes", []):
            with st.expander(f"{cand['service_name']} — Heuristic Score: {cand['score']:.2f}"):
                for ev in cand.get("supporting_evidence", []):
                    st.markdown(f"- {ev}")
