# SentinelOps — Manual Screenshot Checklist

1. **Start Backend** (Terminal 1): `.\scripts\run_backend.ps1`
2. **Start Dashboard** (Terminal 2): `.\scripts\run_dashboard.ps1`
3. **Open Browser**: Navigate to `http://127.0.0.1:8501`
4. **Capture & Save to `demo/screenshots/`**:
   - `01_dashboard_overview.png` — Overview page (`Online` status cards)
   - `02_incident_details.png` — Incidents page (filtered list + JSON details)
   - `03_investigation_findings.png` — Investigation page (collected evidence)
   - `04_root_cause_analysis.png` — Investigation page (ranked hypotheses)
   - `05_remediation_recommendation.png` — Remediation page (`PENDING` action)
   - `06_remediation_approval.png` — Remediation page (`APPROVED` action)
5. **Privacy Check**: Ensure no personal paths, tokens, or `.env` values are visible.
