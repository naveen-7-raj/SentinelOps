"""Transparent, deterministic, evidence-based root cause analyzer."""

from __future__ import annotations

from typing import Any

from src.agent.schemas import RootCauseHypothesis


def _build_hypothesis(
    cause: str,
    explanation: str,
    supporting: list[str],
    contradicting: list[str],
    alternatives: list[str],
) -> RootCauseHypothesis:
    total = len(supporting) + len(contradicting)
    if total == 0:
        confidence = 0.0
    else:
        raw_conf = (len(supporting) / total) * min(1.0, len(supporting) / 2.0)
        confidence = round(max(0.05, min(0.95, raw_conf)), 2)

    return RootCauseHypothesis(
        cause=cause,
        explanation=explanation,
        supporting_evidence=supporting,
        contradicting_evidence=contradicting,
        confidence=confidence,
        alternative_causes=alternatives,
    )


_ML_TO_CAUSE: dict[str, str] = {
    "cpu_spike": "CPU Resource Saturation",
    "memory_leak": "Memory Leak or Exhaustion",
    "db_connection_exhaustion": "Database Connection Pool Exhaustion",
    "api_latency_degradation": "API Service Degradation",
    "error_rate_spike": "API Service Degradation",
}


def analyze_root_causes(
    stats_by_metric: dict[str, dict[str, Any]],
    predicted_incident_type: str | None = None,
    detection_confidence: float | None = None,
) -> list[RootCauseHypothesis]:
    """Evaluate multiple candidate root causes from collected metric statistics and ML signals."""
    available_stats = {m: s for m, s in stats_by_metric.items() if s.get("available")}
    if not available_stats:
        return []

    hypotheses: list[RootCauseHypothesis] = []

    cpu = available_stats.get("cpu_usage", {})
    mem = available_stats.get("memory_usage", {})
    lat = available_stats.get("api_latency_ms", {})
    err = available_stats.get("error_rate", {})
    db = available_stats.get("db_connections", {})

    # 1. CPU / Compute Saturation
    if cpu:
        sup, con = [], []
        if cpu["max"] >= 80.0:
            sup.append(f"CPU usage peaked at {cpu['max']:.1f}%")
        else:
            con.append(f"CPU usage remained moderate (max {cpu['max']:.1f}%)")
        if lat and lat["max"] >= 150.0:
            sup.append(f"API latency elevated (max {lat['max']:.1f} ms)")
        if sup:
            hypotheses.append(
                _build_hypothesis(
                    cause="CPU Resource Saturation",
                    explanation="Sustained high CPU utilization may indicate compute contention.",
                    supporting=sup,
                    contradicting=con,
                    alternatives=["Traffic surge", "Inefficient background job"],
                )
            )

    # 2. Memory Leak
    if mem:
        sup, con = [], []
        if mem["max"] >= 80.0 or mem["recent_change"] >= 10.0:
            sup.append(f"Memory usage reached {mem['max']:.1f}% (change {mem['recent_change']:+.1f}%)")
        else:
            con.append(f"Memory usage stable (max {mem['max']:.1f}%)")
        if sup:
            hypotheses.append(
                _build_hypothesis(
                    cause="Memory Leak or Exhaustion",
                    explanation="Rising memory utilization over the window suggests a potential leak.",
                    supporting=sup,
                    contradicting=con,
                    alternatives=["Cache growth", "Traffic-driven heap expansion"],
                )
            )

    # 3. Database Connection Exhaustion
    if db:
        sup, con = [], []
        if db["max"] >= 350.0:
            sup.append(f"Database connections peaked at {db['max']:.0f}")
        else:
            con.append(f"Database connections below saturation (max {db['max']:.0f})")
        if lat and lat["max"] >= 300.0:
            sup.append(f"API latency spiked to {lat['max']:.1f} ms")
        if sup:
            hypotheses.append(
                _build_hypothesis(
                    cause="Database Connection Pool Exhaustion",
                    explanation="High connection count with elevated latency suggests pool contention.",
                    supporting=sup,
                    contradicting=con,
                    alternatives=["Slow database queries", "Downstream lock contention"],
                )
            )

    # 4. Service Degradation / Error Surge
    if err or lat:
        sup, con = [], []
        if err and err["max"] >= 5.0:
            sup.append(f"Error rate peaked at {err['max']:.2f}%")
        elif err:
            con.append(f"Error rate remained low (max {err['max']:.2f}%)")
        if lat and lat["max"] >= 500.0:
            sup.append(f"API latency degraded to {lat['max']:.1f} ms")
        if sup:
            hypotheses.append(
                _build_hypothesis(
                    cause="API Service Degradation",
                    explanation="Elevated error rate and/or high latency indicate upstream or service issues.",
                    supporting=sup,
                    contradicting=con,
                    alternatives=["Bad deployment", "Downstream dependency timeout"],
                )
            )

    # Cascading failure check: DB saturation + high latency + elevated errors
    if db and lat and err and db["max"] >= 350.0 and lat["max"] >= 300.0 and err["max"] >= 5.0:
        for h in hypotheses:
            if h.cause == "Database Connection Pool Exhaustion":
                h.supporting_evidence.append(
                    f"Cascading impact: DB saturation coincided with latency={lat['max']:.1f}ms and error_rate={err['max']:.2f}%"
                )

    # Align ML prediction signal as supporting evidence when consistent
    if predicted_incident_type and predicted_incident_type in _ML_TO_CAUSE:
        target_cause = _ML_TO_CAUSE[predicted_incident_type]
        conf_str = f"{detection_confidence:.2f}" if detection_confidence is not None else "n/a"
        for h in hypotheses:
            if h.cause == target_cause:
                h.supporting_evidence.append(
                    f"ML classifier predicted '{predicted_incident_type}' (score={conf_str})"
                )

    hypotheses.sort(key=lambda h: h.confidence, reverse=True)
    return hypotheses
