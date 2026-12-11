"""Overview status, KPI metric cards, and executive summary charts."""

from __future__ import annotations

from typing import Any, Optional

import pandas as pd
import streamlit as st

from src.dashboard.theme import PALETTE, status_badge


def _fmt_bool_status(val: Optional[bool]) -> str:
    if val is None:
        return "Unavailable"
    return "Online" if val else "Unavailable"


def render_overview(
    health: Optional[dict[str, Any]],
    incidents: Optional[list[dict[str, Any]]],
    investigations: Optional[list[dict[str, Any]]],
    remediations: Optional[list[dict[str, Any]]],
    telemetry: Optional[list[dict[str, Any]]] = None,
    services_monitored: Optional[int] = None,
    live_health: Optional[dict[str, Any]] = None,
    docker_health: Optional[dict[str, Any]] = None,
) -> None:
    """Render executive operations overview using live API data."""
    st.markdown("<div class='so-section-title'>System Health & Readiness</div>", unsafe_allow_html=True)
    c1, c2, c3, c4, c5 = st.columns(5)

    backend_ok = health is not None and health.get("status") == "ok"
    c1.metric("Backend API", "Online" if backend_ok else "Unavailable")
    c2.metric("Database", _fmt_bool_status(health.get("database_available") if health else None))
    c3.metric("Dataset", _fmt_bool_status(health.get("dataset_available") if health else None))
    c4.metric("ML Models", _fmt_bool_status(health.get("any_ml_model_ready") if health else None))
    c5.metric("AI Agent", _fmt_bool_status(health.get("agent_available") if health else None))

    st.markdown("<div class='so-section-title' style='margin-top:18px;'>Operational KPIs</div>", unsafe_allow_html=True)
    k1, k2, k3, k4, k5 = st.columns(5)

    if incidents is None:
        k1.metric("Total Incidents", "Unavailable")
        k2.metric("Active Incidents", "Unavailable")
        k3.metric("Critical Incidents", "Unavailable")
    else:
        k1.metric("Total Incidents", len(incidents))
        active_count = sum(
            1 for i in incidents if i.get("status") in {"open", "investigating", "pending"}
        )
        k2.metric("Active Incidents", active_count)
        critical_count = sum(1 for i in incidents if i.get("severity") == "critical")
        k3.metric("Critical Incidents", critical_count)

    if investigations is None:
        k4.metric("Investigations Done", "Unavailable")
    else:
        completed = sum(
            1 for inv in investigations if inv.get("investigation_status") == "completed"
        )
        k4.metric("Investigations Done", completed)

    if remediations is None:
        k5.metric("Pending Approvals", "Unavailable")
    else:
        pending = sum(1 for r in remediations if r.get("approval_status") == "pending")
        k5.metric("Pending Approvals", pending)

    if services_monitored is not None or telemetry is not None or live_health is not None or docker_health is not None:
        s1, s2, s3, s4 = st.columns(4)
        if services_monitored is not None:
            s1.metric("Services Monitored", services_monitored)
        if telemetry is not None:
            anomaly_count = sum(1 for row in telemetry if row.get("is_anomaly") in {1, True})
            s2.metric("Telemetry Anomalies", anomaly_count)
        if live_health is not None:
            s3.metric("Prometheus", "Ready" if live_health.get("prometheus_ready") else "Unavailable")
        if docker_health is not None:
            s4.metric("Docker Engine", "Connected" if docker_health.get("docker_available") else "Unavailable")

    st.divider()
    left_col, right_col = st.columns([1.15, 1])

    with left_col:
        st.markdown("<div class='so-section-title'>Recent Incident Activity</div>", unsafe_allow_html=True)
        if not incidents:
            st.info("No incidents recorded yet.")
        else:
            df_inc = pd.DataFrame(incidents)
            cols = [c for c in ["incident_id", "service_name", "incident_type", "severity", "status", "timestamp"] if c in df_inc.columns]
            st.dataframe(df_inc[cols].head(8), use_container_width=True, hide_index=True)

    with right_col:
        st.markdown("<div class='so-section-title'>Incident Severity Distribution</div>", unsafe_allow_html=True)
        if not incidents:
            st.info("No incident severity data available.")
        else:
            sev_counts = (
                pd.DataFrame(incidents)["severity"]
                .fillna("unknown")
                .value_counts()
                .rename_axis("severity")
                .reset_index(name="count")
            )
            if not sev_counts.empty:
                st.vega_lite_chart(
                    sev_counts,
                    {
                        "background": PALETTE["bg_card"],
                        "mark": {"type": "bar", "cornerRadiusEnd": 4},
                        "encoding": {
                            "x": {"field": "severity", "type": "nominal", "title": "Severity", "axis": {"labelColor": PALETTE["text_secondary"], "titleColor": PALETTE["text_secondary"]}},
                            "y": {"field": "count", "type": "quantitative", "title": "Count", "axis": {"labelColor": PALETTE["text_secondary"], "titleColor": PALETTE["text_secondary"], "gridColor": PALETTE["border"]}},
                            "color": {
                                "field": "severity",
                                "type": "nominal",
                                "scale": {
                                    "domain": ["critical", "high", "medium", "low"],
                                    "range": [PALETTE["critical"], PALETTE["warning"], PALETTE["accent_primary"], PALETTE["accent_secondary"]],
                                },
                                "legend": None,
                            },
                            "tooltip": [{"field": "severity"}, {"field": "count"}],
                        },
                        "height": 230,
                    },
                    use_container_width=True,
                )

    if telemetry:
        st.markdown("<div class='so-section-title' style='margin-top:12px;'>Telemetry Trend (CPU &amp; Latency)</div>", unsafe_allow_html=True)
        df_tel = pd.DataFrame(telemetry)
        if "timestamp" in df_tel.columns and "cpu_usage" in df_tel.columns:
            df_tel = df_tel.sort_values("timestamp").tail(120)
            st.vega_lite_chart(
                df_tel,
                {
                    "background": PALETTE["bg_card"],
                    "mark": {"type": "line", "color": PALETTE["accent_secondary"], "strokeWidth": 2},
                    "encoding": {
                        "x": {"field": "timestamp", "type": "temporal", "title": "Timestamp", "axis": {"labelColor": PALETTE["text_secondary"], "titleColor": PALETTE["text_secondary"]}},
                        "y": {"field": "cpu_usage", "type": "quantitative", "title": "CPU Usage (%)", "axis": {"labelColor": PALETTE["text_secondary"], "titleColor": PALETTE["text_secondary"], "gridColor": PALETTE["border"]}},
                        "tooltip": [{"field": "timestamp", "type": "temporal"}, {"field": "cpu_usage", "type": "quantitative"}],
                    },
                    "height": 220,
                },
                use_container_width=True,
            )
