"""Sidebar navigation and backend configuration for SentinelOps."""

from __future__ import annotations

import streamlit as st

PAGES: tuple[str, ...] = (
    "Overview",
    "Telemetry",
    "Incidents",
    "Investigation",
    "Remediation",
    "Multi-Service",
)


def render_sidebar() -> tuple[str, str, bool]:
    """Render sidebar navigation, backend URL input, and refresh control."""
    with st.sidebar:
        st.markdown("## SENTINELOPS")
        st.caption("Autonomous AI Incident Investigator")
        st.divider()

        page = st.radio("Navigation", PAGES, index=0)
        st.divider()

        base_url = st.text_input(
            "Backend API URL",
            value="http://127.0.0.1:8000",
            help="Local FastAPI backend base URL.",
        )
        refresh = st.button("Refresh Data", use_container_width=True)

    return str(page), base_url.strip(), refresh
