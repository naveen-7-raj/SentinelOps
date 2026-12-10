# SentinelOps — Technical Interview Preparation

## A. Project Overview
- **What problem does SentinelOps solve?** Reduces manual triage during infrastructure incidents by combining ML anomaly detection, deterministic evidence-based root-cause analysis, and human-approved remediation planning.
- **How is it different from a monitoring dashboard?** It doesn't just plot metrics—it collects multi-metric evidence, evaluates competing hypotheses with supporting/contradicting evidence, and enforces a human-in-the-loop approval gate.

## B. Machine Learning
- **Why Isolation Forest, Random Forest, and XGBoost?** Isolation Forest detects anomalies without labels; Random Forest and XGBoost (`tree_method="hist"`) provide interpretable, CPU-friendly multi-class incident classification.
- **How is data leakage prevented?** Chronological 70/15/15 splitting before causal rolling feature engineering; `timestamp`, `incident_type`, and `is_anomaly` are excluded from `X`; `SimpleImputer` and `StandardScaler` are fit on `X_train` only.

## C. AI Investigation & Safety
- **How does the agent avoid unsupported conclusions?** If telemetry is missing, `InvestigationEngine` returns `insufficient_evidence` with `confidence=0.0` instead of guessing.
- **How are unsafe operations prevented?** `RemediationRecommendation` enforces `requires_human_approval=True`, `repository.py` blocks invalid state transitions, and no OS/shell commands exist.
