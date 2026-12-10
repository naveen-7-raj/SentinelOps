"""Human-in-the-loop remediation approval panel."""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.dashboard.api_client import SentinelOpsClient


def render_remediation_panel(
    client: SentinelOpsClient,
    remediations: list[dict[str, Any]],
) -> None:
    """Display remediation recommendations with Approve/Reject API controls."""
    if not remediations:
        st.info("No remediation recommendations available.")
        return

    st.caption(
        "All actions are simulated and require explicit human approval. "
        "No OS commands or infrastructure changes are executed."
    )

    for rec in remediations:
        action_id = str(rec.get("action_id", ""))
        status = str(rec.get("approval_status", "pending"))
        with st.container(border=True):
            st.markdown(f"#### {action_id} — `{status.upper()}`")
            st.markdown(f"**Action:** {rec.get('action')}")
            st.markdown(f"**Reason:** {rec.get('reason')}")
            st.markdown(f"**Expected Effect:** {rec.get('expected_effect')}")
            st.markdown(f"**Risk Level:** `{rec.get('risk_level')}`")

            if status == "pending":
                c1, c2, _ = st.columns([1, 1, 4])
                if c1.button("Approve", key=f"approve_{action_id}", type="primary"):
                    resp = client.approve_remediation(action_id)
                    if resp.ok:
                        st.success(f"Action {action_id} approved.")
                        st.rerun()
                    else:
                        st.error(resp.error or "Approval failed.")
                if c2.button("Reject", key=f"reject_{action_id}"):
                    resp = client.reject_remediation(action_id)
                    if resp.ok:
                        st.warning(f"Action {action_id} rejected.")
                        st.rerun()
                    else:
                        st.error(resp.error or "Rejection failed.")
