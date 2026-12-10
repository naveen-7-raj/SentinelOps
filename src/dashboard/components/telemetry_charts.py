"""Telemetry monitoring charts using actual API data."""

from __future__ import annotations

from typing import Any

import pandas as pd
import streamlit as st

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
        df["timestamp"] = pd.to_datetime(df["timestamp"])
        df = df.sort_values("timestamp").set_index("timestamp")
    return df


def render_telemetry_charts(telemetry_payload: dict[str, Any]) -> None:
    """Render telemetry charts or an explicit empty state."""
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

    cols = st.columns(2)
    for idx, (metric, label) in enumerate(TELEMETRY_CHARTS):
        with cols[idx % 2]:
            st.markdown(f"**{label}**")
            if metric in df.columns:
                st.line_chart(df[[metric]], height=220)
            else:
                st.caption(f"Metric `{metric}` not present in telemetry.")
