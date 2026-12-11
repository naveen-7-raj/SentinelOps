# SentinelOps — 3–5 Minute Demo Video Script

**Windows Free Recording**: Press `Win + G` (Xbox Game Bar) or use OBS Studio.

1. **0:00–0:35 — Problem & Overview**: Introduce alert fatigue and manual triage; show `README.md` architecture diagram.
2. **0:35–1:25 — Live Dashboard Overview & Telemetry**: Open `http://localhost:8501`, show `ONLINE` status header, 5 subsystem cards, and `Telemetry` charts.
3. **1:25–2:25 — Incident Creation & Investigation**: Open `Incidents` → **Create Simulated Incident** (`POST /api/predict` + `POST /api/incidents`) → `Investigation` → **Run AI Investigation** (show supporting/contradicting evidence).
4. **2:25–3:25 — Multi-Service Cascading Failure**: Open `Multi-Service` tab → show 6 service cards, dependency table, and **Investigate Latest Fault Window** (`database_service` root cause + propagation chain).
5. **3:25–4:15 — Human-Approved Remediation**: Open `Remediation` → click **Approve** (persisted in SQLite; zero OS commands executed).
6. **4:15–4:45 — Closing**: Summarize `68` passing tests, Python 3.12 CI, and honest synthetic-data limitations.
