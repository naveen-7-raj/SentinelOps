"""Human-in-the-loop remediation approval panel."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from src.dashboard.api_client import SentinelOpsClient
from src.dashboard.theme import PALETTE, status_badge


def _status_tone(status: str) -> str:
    s = status.lower()
    if s == "approved":
        return "success"
    if s == "rejected":
        return "critical"
    return "warning"


def _risk_tone(risk: str) -> str:
    r = risk.lower()
    if r == "high":
        return "critical"
    if r == "medium":
        return "warning"
    return "info"


def render_remediation_panel(
    client: SentinelOpsClient,
    remediations: list[dict[str, Any]],
) -> None:
    """Display remediation recommendations with Approve/Reject API controls."""
    st.markdown(
        f"""
        <div class="so-card-muted" style="border-left:3px solid {PALETTE['warning']};">
            <strong style="color:{PALETTE['text_primary']};">Simulated Remediation Boundary</strong>
            <div class="so-muted" style="margin-top:2px;">
                All actions are simulated and require explicit human approval. No OS commands or infrastructure changes are executed.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if not remediations:
        st.info("No remediation recommendations available.")
        return

    for rec in remediations:
        action_id = str(rec.get("action_id", ""))
        status = str(rec.get("approval_status", "pending"))
        risk = str(rec.get("risk_level", "unknown"))
        incident_id = str(rec.get("incident_id", "N/A"))

        badge_status = status_badge(status.upper(), _status_tone(status))
        badge_risk = status_badge(f"Risk: {risk}", _risk_tone(risk))

        st.markdown(
            f"""
            <div class="so-card">
                <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;">
                    <div style="font-weight:700;font-size:1.0rem;color:{PALETTE['text_primary']};">
                        {html.escape(action_id)}
                        <span class="so-muted" style="font-weight:400;margin-left:8px;">Incident: {html.escape(incident_id)}</span>
                    </div>
                    <div>{badge_risk} {badge_status}</div>
                </div>
                <div style="margin-top:10px;color:{PALETTE['text_primary']};font-size:0.92rem;">
                    <strong>Action:</strong> {html.escape(str(rec.get('action', '')))}
                </div>
                <div class="so-muted" style="margin-top:4px;">
                    <strong>Reason:</strong> {html.escape(str(rec.get('reason', '')))}
                </div>
                <div class="so-muted" style="margin-top:4px;">
                    <strong>Expected Effect:</strong> {html.escape(str(rec.get('expected_effect', '')))}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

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

    st.divider()
    st.markdown("<div class='so-section-title'>Controlled Docker Infrastructure Remediation</div>", unsafe_allow_html=True)
    dh_resp = client.get_docker_remediation_health()
    docker_ok = bool(dh_resp.ok and dh_resp.data.get("docker_available"))
    st.markdown(
        status_badge("DOCKER ENGINE CONNECTED" if docker_ok else "DOCKER ENGINE UNAVAILABLE", "success" if docker_ok else "critical"),
        unsafe_allow_html=True,
    )
    dr_resp = client.get_docker_remediation_recommendations()
    if dr_resp.ok:
        d_recs = dr_resp.data.get("recommendations", [])
        if not d_recs:
            st.caption("No Docker remediation requests recorded.")
        for drec in d_recs:
            rid = str(drec.get("remediation_id", ""))
            dstatus = str(drec.get("approval_status", "PENDING_APPROVAL"))
            with st.container(border=True):
                st.markdown(
                    f"**{rid}** | Target: `{drec.get('container_name')}` (`{str(drec.get('container_id', ''))[:12]}`) | "
                    f"Action: `{drec.get('proposed_action')}` | Status: `{dstatus}` | Recovery Verified: `{drec.get('recovery_verified')}`"
                )
                st.caption(f"Reason: {drec.get('reason')} | Expires: {drec.get('expires_at')}")
                if dstatus == "PENDING_APPROVAL":
                    confirm = st.checkbox(f"Confirm restart of `{drec.get('container_name')}`", key=f"chk_{rid}")
                    b1, b2, _ = st.columns([1, 1, 4])
                    if b1.button("Approve & Execute", key=f"d_app_{rid}", type="primary", disabled=not confirm):
                        res = client.approve_docker_remediation(rid)
                        if res.ok:
                            st.success(f"Executed {rid}: {res.data.get('approval_status')}")
                            st.rerun()
                        else:
                            st.error(res.error or "Execution failed.")
                    if b2.button("Reject", key=f"d_rej_{rid}"):
                        res = client.reject_docker_remediation(rid)
                        if res.ok:
                            st.warning(f"Rejected {rid}.")
                            st.rerun()
                        else:
                            st.error(res.error or "Rejection failed.")
