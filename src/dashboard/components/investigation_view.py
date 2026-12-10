"""AI investigation trigger and structured report viewer."""

from __future__ import annotations

from typing import Any

import streamlit as st

from src.dashboard.api_client import SentinelOpsClient


def render_investigation_view(
    client: SentinelOpsClient,
    incidents: list[dict[str, Any]],
) -> None:
    """Allow users to trigger investigations and inspect evidence/hypotheses."""
    if not incidents:
        st.info("No incidents available to investigate. Create an incident first.")
        return

    ids = [str(i["incident_id"]) for i in incidents]
    selected_id = st.selectbox("Select Incident to Investigate", ids)

    if st.button("Run AI Investigation", type="primary"):
        with st.spinner(f"Investigating {selected_id}..."):
            resp = client.investigate_incident(selected_id)
        if not resp.ok:
            st.error(resp.error or "Investigation failed.")
        else:
            st.session_state["last_investigation"] = resp.data

    inv_data = st.session_state.get("last_investigation")
    if not inv_data:
        st.caption("Select an incident and click 'Run AI Investigation' to view results.")
        return

    report = inv_data.get("report", {})
    status = report.get("investigation_status", "unknown")
    st.markdown(f"**Investigation Status:** `{status}` | **Overall Confidence:** `{report.get('confidence', 0.0):.2f}`")
    st.write(report.get("summary", ""))

    if status == "insufficient_evidence":
        st.warning(
            "Insufficient telemetry evidence was available in the incident window "
            "to form root cause hypotheses."
        )

    st.subheader("Collected Evidence")
    evidence = report.get("collected_evidence", [])
    if not evidence:
        st.caption("No evidence collected.")
    else:
        for ev in evidence:
            st.markdown(
                f"- **[{ev.get('evidence_id')}]** `{ev.get('source')}` — {ev.get('observation')} "
                f"(relevance: `{ev.get('relevance', 0.0):.2f}`)"
            )

    st.subheader("Root Cause Hypotheses (Candidate Causes, Not Confirmed)")
    hypotheses = report.get("root_cause_hypotheses", [])
    if not hypotheses:
        st.caption("No root cause hypotheses generated.")
    else:
        for hyp in hypotheses:
            with st.expander(
                f"{hyp.get('cause')} — Confidence: {hyp.get('confidence', 0.0):.2f}",
                expanded=True,
            ):
                st.write(hyp.get("explanation", ""))
                st.markdown("**Supporting Evidence:**")
                for s in hyp.get("supporting_evidence", []):
                    st.markdown(f"  - {s}")
                st.markdown("**Contradicting Evidence:**")
                contradicting = hyp.get("contradicting_evidence", [])
                if contradicting:
                    for c in contradicting:
                        st.markdown(f"  - {c}")
                else:
                    st.caption("  None recorded.")
                alts = hyp.get("alternative_causes", [])
                if alts:
                    st.markdown(f"**Alternative Causes:** {', '.join(alts)}")
