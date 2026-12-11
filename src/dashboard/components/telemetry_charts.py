"""Telemetry monitoring charts using actual API data."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

from src.dashboard.theme import PALETTE

TELEMETRY_CHARTS: tuple[tuple[str, str], ...] = (
    ("cpu_usage", "CPU Usage (%)"),
    ("memory_usage", "Memory Usage (%)"),
    ("api_latency_ms", "API Latency (ms)"),
    ("error_rate", "Error Rate (%)"),
    ("db_connections", "Database Connections (count)"),
    ("request_rate", "Request Rate (req/s)"),
)


def prepare_telemetry_frame(records: list[dict[str, Any]]) -> pd.DataFrame:
    """Convert API telemetry records into a chronologically sorted DataFrame."""
    if not records:
        return pd.DataFrame()
    df = pd.DataFrame(records)
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"], errors="coerce")
        df = df.dropna(subset=["timestamp"]).sort_values("timestamp").set_index("timestamp")
    return df


def render_telemetry_charts(telemetry_payload: dict[str, Any]) -> None:
    """Render telemetry charts with metric/service filters and anomaly highlighting."""
    if not telemetry_payload.get("available"):
        st.info(
            telemetry_payload.get(
                "message",
                "Telemetry dataset is unavailable. Run the simulation and preprocessing pipeline.",
            )
        )
        return

    df = prepare_telemetry_frame(telemetry_payload.get("records", []))
    if df.empty:
        st.info("No telemetry records returned by the backend.")
        return

    # Optional service filter if service_name is present
    f1, f2 = st.columns([1, 2])
    with f1:
        if "service_name" in df.columns:
            services = ["All"] + sorted(df["service_name"].dropna().unique().tolist())
            selected_svc = st.selectbox("Service", services, index=0)
            if selected_svc != "All":
                df = df[df["service_name"] == selected_svc]
        else:
            st.caption("Single-service telemetry stream")

    with f2:
        metric_options = [m for m, _ in TELEMETRY_CHARTS if m in df.columns]
        selected_metrics = st.multiselect(
            "Visible Metrics",
            options=metric_options,
            default=metric_options,
            format_func=lambda m: dict(TELEMETRY_CHARTS).get(m, m),
        )

    if not selected_metrics:
        st.info("Select at least one metric to display.")
        return

    chart_df = df.reset_index()
    has_anomaly = "is_anomaly" in chart_df.columns

    cols = st.columns(2)
    for idx, metric in enumerate(selected_metrics):
        label = dict(TELEMETRY_CHARTS).get(metric, metric)
        with cols[idx % 2]:
            st.markdown(f"<div class='so-section-title'>{label}</div>", unsafe_allow_html=True)
            sub = chart_df.dropna(subset=["timestamp", metric])
            if sub.empty:
                st.caption(f"No valid points for `{metric}`.")
                continue

            layers: list[dict[str, Any]] = [
                {
                    "mark": {"type": "line", "color": PALETTE["accent_secondary"], "strokeWidth": 2},
                    "encoding": {
                        "x": {
                            "field": "timestamp",
                            "type": "temporal",
                            "title": "Time",
                            "axis": {"labelColor": PALETTE["text_secondary"], "titleColor": PALETTE["text_secondary"]},
                        },
                        "y": {
                            "field": metric,
                            "type": "quantitative",
                            "title": label,
                            "axis": {
                                "labelColor": PALETTE["text_secondary"],
                                "titleColor": PALETTE["text_secondary"],
                                "gridColor": PALETTE["border"],
                            },
                        },
                        "tooltip": [
                            {"field": "timestamp", "type": "temporal"},
                            {"field": metric, "type": "quantitative"},
                        ],
                    },
                }
            ]

            if has_anomaly:
                anomalies = sub[sub["is_anomaly"].isin([1, True])]
                if not anomalies.empty:
                    layers.append(
                        {
                            "data": {"values": anomalies[["timestamp", metric]].assign(timestamp=anomalies["timestamp"].astype(str)).to_dict("records")},
                            "mark": {"type": "point", "color": PALETTE["critical"], "size": 55, "filled": True},
                            "encoding": {
                                "x": {"field": "timestamp", "type": "temporal"},
                                "y": {"field": metric, "type": "quantitative"},
                                "tooltip": [
                                    {"field": "timestamp", "type": "temporal"},
                                    {"field": metric, "type": "quantitative"},
                                ],
                            },
                        }
                    )

            st.vega_lite_chart(
                sub[["timestamp", metric]].assign(timestamp=sub["timestamp"].astype(str)),
                {
                    "background": PALETTE["bg_card"],
                    "layer": layers,
                    "height": 230,
                },
                use_container_width=True,
            )
