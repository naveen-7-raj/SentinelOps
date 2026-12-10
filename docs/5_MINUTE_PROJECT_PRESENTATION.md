# SentinelOps — 5-Minute Project Presentation Script

- **0:00–0:40 — Problem & Motivation**: Modern distributed systems generate high-volume telemetry, and manual incident triage is slow and error-prone. I built **SentinelOps**, a CPU-friendly, zero-budget AI incident investigation platform.
- **0:40–1:30 — Architecture**: Modular Python pipeline: synthetic telemetry simulation → causal preprocessing → ML detection/classification → deterministic investigation agent → FastAPI + SQLite → Streamlit dashboard.
- **1:30–2:30 — ML Pipeline**: Uses Isolation Forest (unsupervised), Random Forest, and XGBoost (`tree_method="hist"`), with strict chronological 70/15/15 splitting and train-only scaling to prevent data leakage.
- **2:30–3:40 — AI Incident Investigation**: Six read-only tools gather metric history, statistics, correlations, and timelines. The analyzer ranks candidate root causes with supporting and contradicting evidence, or returns `insufficient_evidence`.
- **3:40–4:30 — Human-Approved Remediation**: All recommended actions are simulated and gated by mandatory human approval (`Approve` / `Reject` in the UI, persisted in SQLite).
- **4:30–5:00 — Results & Future Work**: Verified in GitHub Actions CI on Python 3.12 (`pytest` + full pipeline/training smoke run). Future work includes overlapping multi-service faults and optional local LLM summarization.
