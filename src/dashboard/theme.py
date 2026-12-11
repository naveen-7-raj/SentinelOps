"""Centralized enterprise dark theme and reusable UI helpers for SentinelOps."""

from __future__ import annotations

import html
from typing import Optional

import streamlit as st

PALETTE: dict[str, str] = {
    "bg_main": "#0B1020",
    "bg_sidebar": "#101729",
    "bg_card": "#151F33",
    "bg_secondary": "#1B2740",
    "accent_primary": "#8B5CF6",
    "accent_secondary": "#22D3EE",
    "success": "#22C55E",
    "warning": "#F59E0B",
    "critical": "#EF4444",
    "text_primary": "#F8FAFC",
    "text_secondary": "#94A3B8",
    "border": "#24324D",
}


def inject_enterprise_theme() -> None:
    """Inject global CSS for the SentinelOps dark enterprise interface."""
    p = PALETTE
    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {{
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }}

        .stApp {{
            background-color: {p['bg_main']};
            color: {p['text_primary']};
        }}

        [data-testid="stSidebar"] {{
            background-color: #101729;
            border-right: 1px solid #24324D;
        }}

        @media (min-width: 768px) {{
            [data-testid="stSidebar"][aria-expanded="true"] {{
                min-width: 260px !important;
                max-width: 280px !important;
                width: 268px !important;
            }}
        }}

        [data-testid="stSidebar"] .stRadio > div {{
            gap: 0.3rem;
        }}

        [data-testid="stSidebar"] .stRadio label {{
            padding: 8px 12px;
            border-radius: 8px;
            border-left: 3px solid transparent;
            color: #94A3B8;
            transition: background-color 0.15s ease, color 0.15s ease;
        }}

        [data-testid="stSidebar"] .stRadio label:has(input:checked) {{
            background-color: #1B2740;
            border-left: 3px solid #8B5CF6;
            color: #F8FAFC !important;
            font-weight: 600;
        }}

        [data-testid="stMetric"] {{
            background-color: {p['bg_card']};
            border: 1px solid {p['border']};
            border-top: 2px solid {p['accent_primary']};
            border-radius: 10px;
            padding: 14px 16px;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
        }}

        [data-testid="stMetricLabel"] {{
            color: {p['text_secondary']} !important;
            font-size: 0.78rem !important;
            font-weight: 500 !important;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }}

        [data-testid="stMetricValue"] {{
            color: {p['text_primary']} !important;
            font-size: 1.55rem !important;
            font-weight: 700 !important;
        }}

        .stButton > button[kind="primary"] {{
            background-color: {p['accent_primary']};
            border-color: {p['accent_primary']};
            color: {p['text_primary']};
            font-weight: 600;
            border-radius: 8px;
        }}

        .stButton > button[kind="primary"]:hover {{
            background-color: #7C3AED;
            border-color: #7C3AED;
        }}

        .stButton > button {{
            border-radius: 8px;
            border-color: {p['border']};
        }}

        [data-testid="stExpander"] {{
            background-color: {p['bg_card']};
            border: 1px solid {p['border']};
            border-radius: 10px;
        }}

        h1, h2, h3, h4 {{
            color: {p['text_primary']};
            letter-spacing: -0.015em;
        }}

        .so-card {{
            background-color: {p['bg_card']};
            border: 1px solid {p['border']};
            border-radius: 10px;
            padding: 16px 18px;
            margin-bottom: 12px;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.2);
        }}

        .so-card-muted {{
            background-color: {p['bg_secondary']};
            border: 1px solid {p['border']};
            border-radius: 8px;
            padding: 12px 14px;
            margin-bottom: 10px;
        }}

        .so-badge {{
            display: inline-block;
            padding: 3px 10px;
            border-radius: 999px;
            font-size: 0.74rem;
            font-weight: 600;
            letter-spacing: 0.03em;
            text-transform: uppercase;
        }}

        .so-header-bar {{
            background-color: {p['bg_card']};
            border: 1px solid {p['border']};
            border-radius: 12px;
            padding: 16px 20px;
            margin-bottom: 18px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            flex-wrap: wrap;
            gap: 12px;
        }}

        .so-section-title {{
            font-size: 1.05rem;
            font-weight: 600;
            color: {p['text_primary']};
            margin: 10px 0 8px 0;
        }}

        .so-muted {{
            color: {p['text_secondary']};
            font-size: 0.85rem;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def status_badge(label: str, tone: str = "neutral") -> str:
    """Return an HTML pill badge for status or severity."""
    tone_map = {
        "success": PALETTE["success"],
        "warning": PALETTE["warning"],
        "critical": PALETTE["critical"],
        "primary": PALETTE["accent_primary"],
        "info": PALETTE["accent_secondary"],
        "neutral": PALETTE["text_secondary"],
    }
    color = tone_map.get(tone, PALETTE["text_secondary"])
    safe_label = html.escape(str(label))
    return (
        f"<span class='so-badge' style='background:{color}22;color:{color};"
        f"border:1px solid {color}55;'>{safe_label}</span>"
    )


def render_page_header(
    title: str,
    description: str,
    backend_online: bool,
    last_updated: Optional[str] = None,
) -> None:
    """Render a consistent enterprise top header bar."""
    badge = status_badge("ONLINE" if backend_online else "OFFLINE", "success" if backend_online else "critical")
    updated_html = (
        f"<div class='so-muted' style='margin-top:4px;font-size:0.76rem;'>Updated: {html.escape(last_updated)}</div>"
        if last_updated
        else ""
    )
    st.markdown(
        f"""
        <div class="so-header-bar">
            <div>
                <div style="font-size:1.35rem;font-weight:700;color:{PALETTE['text_primary']};">
                    {html.escape(title)}
                </div>
                <div class="so-muted" style="margin-top:2px;">
                    {html.escape(description)}
                </div>
            </div>
            <div style="text-align:right;">
                {badge}
                {updated_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
