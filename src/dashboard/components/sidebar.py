"""Sidebar navigation and backend configuration for SentinelOps."""

from __future__ import annotations

from typing import Optional

import streamlit as st

from src.dashboard.theme import PALETTE, status_badge

PAGES: tuple[str, ...] = (
    "Overview",
    "Telemetry",
    "Live Monitoring",
    "Incidents",
    "Investigation",
    "Remediation",
    "Multi-Service",
)

PAGE_LABELS: dict[str, str] = {
    "Overview": "◈ Overview",
    "Telemetry": "∿ Telemetry",
    "Live Monitoring": "◉ Live Monitoring",
    "Incidents": "⚑ Incidents",
    "Investigation": "⌕ Investigation",
    "Remediation": "✓ Remediation",
    "Multi-Service": "⬡ Multi-Service Monitoring",
}


def render_sidebar(backend_online: Optional[bool] = None) -> tuple[str, str, bool]:
    """Render sidebar navigation, backend URL input, and refresh control."""
    with st.sidebar:
        st.markdown(
            f"""
            <div style="padding:4px 0 8px 0;">
                <div style="display:flex;align-items:center;gap:8px;">
                    <span style="display:inline-flex;align-items:center;justify-content:center;
                        width:28px;height:28px;border-radius:7px;
                        background:{PALETTE['accent_primary']}22;
                        border:1px solid {PALETTE['accent_primary']};
                        color:{PALETTE['accent_primary']};font-weight:700;">S</span>
                    <div>
                        <div style="font-weight:700;font-size:1.05rem;letter-spacing:0.04em;color:{PALETTE['text_primary']};">
                            SENTINELOPS
                        </div>
                        <div style="font-size:0.68rem;letter-spacing:0.06em;color:{PALETTE['text_secondary']};">
                            AI INCIDENT INTELLIGENCE
                        </div>
                    </div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.divider()

        page = st.radio(
            "Navigation",
            PAGES,
            index=0,
            format_func=lambda key: PAGE_LABELS.get(key, key),
            label_visibility="collapsed",
        )
        st.divider()

        if backend_online is not None:
            badge = status_badge(
                "ONLINE" if backend_online else "OFFLINE",
                "success" if backend_online else "critical",
            )
            st.markdown(
                f"<div style='margin-bottom:10px;'><span class='so-muted' style='margin-right:6px;'>Backend:</span>{badge}</div>",
                unsafe_allow_html=True,
            )

        base_url = st.text_input(
            "Backend API URL",
            value="http://127.0.0.1:8000",
            help="Local FastAPI backend base URL.",
        )
        refresh = st.button("Refresh Data", use_container_width=True, type="primary")

    return str(page), base_url.strip(), refresh
