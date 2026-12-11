"""Live Prometheus/OpenTelemetry monitoring view for SentinelOps v0.4.0."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.dashboard.api_client import SentinelOpsClient
from src.dashboard.theme import PALETTE, status_badge


def render_live_monitoring_view(client: SentinelOpsClient) -> None:
    """Render live telemetry connection status, service availability, and real metrics."""
    health_resp = client.get_live_telemetry_health()
    if not health_resp.ok:
        st.warning(health_resp.error or "Live telemetry API is unavailable.")
        return

    health = health_resp.data or {}
    prom_ok = bool(health.get("prometheus_ready"))
    last_collected = health.get("last_collected_at") or "Never"

    c1, c2, c3 = st.columns([1.2, 1.5, 1])
    with c1:
        badge = status_badge("PROMETHEUS READY" if prom_ok else "PROMETHEUS UNAVAILABLE", "success" if prom_ok else "critical")
        st.markdown(f"<div style='padding-top:6px;'>{badge}</div>", unsafe_allow_html=True)
    with c2:
        st.caption(f"Last Collection: `{last_collected}` | Origin: `real_measured`")
    with c3:
        if st.button("Collect Live Telemetry", type="primary", use_container_width=True):
            res = client.collect_live_telemetry()
            if res.ok:
                st.success(f"Ingested {res.data.get('ingested_count', 0)} new samples.")
                st.rerun()
            else:
                st.error(res.error or "Collection failed.")

    st.divider()
    svc_resp = client.get_live_telemetry_services()
    if svc_resp.ok:
        services = svc_resp.data.get("services", [])
        st.markdown("<div class='so-section-title'>Monitored Service Availability</div>", unsafe_allow_html=True)
        if services:
            st.dataframe(pd.DataFrame(services), use_container_width=True, hide_index=True)

    latest_resp = client.get_live_telemetry_latest(limit=100)
    if not latest_resp.ok:
        st.warning(latest_resp.error or "Unable to fetch latest live telemetry.")
        return

    records = latest_resp.data.get("records", [])
    st.markdown("<div class='so-section-title' style='margin-top:12px;'>Latest Measured Samples</div>", unsafe_allow_html=True)
    if not records:
        st.info("No live telemetry samples persisted yet. Click 'Collect Live Telemetry' above.")
        return

    df = pd.DataFrame(records)
    cols = [c for c in ["timestamp", "service_name", "metric_name", "metric_value", "source", "data_origin"] if c in df.columns]
    st.dataframe(df[cols].head(25), use_container_width=True, hide_index=True)

    st.divider()
    st.markdown("<div class='so-section-title'>Real-Time Statistical Anomaly Detection</div>", unsafe_allow_html=True)
    d1, d2 = st.columns([2, 1])
    with d1:
        st.caption("Method: `statistical_anomaly_detection` (18-feature ML models are schema-incompatible with 4-signal HTTP telemetry)")
    with d2:
        if st.button("Run Real-Time Detection", use_container_width=True):
            det_res = client.evaluate_live_detection()
            if det_res.ok:
                st.info(f"Detection status: `{det_res.data.get('status')}`")
                st.rerun()
            else:
                st.error(det_res.error or "Detection evaluation failed.")

    anom_resp = client.get_detection_anomalies(limit=10)
    if anom_resp.ok:
        anoms = anom_resp.data.get("anomalies", [])
        if anoms:
            st.dataframe(pd.DataFrame(anoms), use_container_width=True, hide_index=True)
        else:
            st.caption("No live-detected incidents recorded yet.")
