"""Deterministic multi-service telemetry simulator with topology-aware fault propagation."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd

from src.simulation.service_topology import ServiceTopology

SERVICE_PROFILES: dict[str, dict[str, float]] = {
    "api_gateway": {
        "cpu": 35.0, "mem": 45.0, "lat": 25.0, "err": 0.2,
        "rps": 320.0, "db": 0.0, "queue": 0.0, "net": 8.0,
    },
    "auth_service": {
        "cpu": 28.0, "mem": 40.0, "lat": 30.0, "err": 0.15,
        "rps": 180.0, "db": 15.0, "queue": 0.0, "net": 10.0,
    },
    "user_service": {
        "cpu": 25.0, "mem": 48.0, "lat": 35.0, "err": 0.2,
        "rps": 150.0, "db": 40.0, "queue": 5.0, "net": 12.0,
    },
    "payment_service": {
        "cpu": 30.0, "mem": 52.0, "lat": 65.0, "err": 0.1,
        "rps": 90.0, "db": 35.0, "queue": 10.0, "net": 15.0,
    },
    "database_service": {
        "cpu": 40.0, "mem": 65.0, "lat": 18.0, "err": 0.05,
        "rps": 260.0, "db": 180.0, "queue": 0.0, "net": 6.0,
    },
    "notification_service": {
        "cpu": 18.0, "mem": 35.0, "lat": 45.0, "err": 0.3,
        "rps": 70.0, "db": 0.0, "queue": 45.0, "net": 14.0,
    },
}


@dataclass(frozen=True)
class MultiServiceFault:
    """Defines an initiating fault and its propagation parameters."""

    fault_type: str
    initiating_service: str
    start_step: int
    duration_steps: int
    propagation_delay_steps: int = 2
    severity: float = 0.85


def _upstream_hops(topology: ServiceTopology, root_service: str) -> dict[str, int]:
    """BFS upstream from failing service to find affected callers and hop distance."""
    hops: dict[str, int] = {root_service: 0}
    queue: deque[str] = deque([root_service])
    while queue:
        curr = queue.popleft()
        for caller in topology.get_upstream(curr):
            if caller not in hops:
                hops[caller] = hops[curr] + 1
                queue.append(caller)
    return hops


def generate_multi_service_telemetry(
    n_steps: int = 600,
    start_time: str = "2026-01-01 00:00:00",
    freq: str = "1min",
    seed: int = 42,
    topology: ServiceTopology | None = None,
    faults: list[MultiServiceFault] | None = None,
) -> pd.DataFrame:
    """Generate chronologically ordered multi-service telemetry with fault propagation."""
    if n_steps < 30:
        raise ValueError("n_steps must be at least 30.")

    topo = topology or ServiceTopology()
    rng = np.random.default_rng(seed)
    timestamps = pd.date_range(start=pd.Timestamp(start_time), periods=n_steps, freq=freq)
    minutes = np.arange(n_steps, dtype=float)
    diurnal = 0.5 * (1.0 + np.sin(2.0 * np.pi * (minutes - 360.0) / 1440.0))

    frames: list[pd.DataFrame] = []
    for svc in topo.services:
        prof = SERVICE_PROFILES.get(svc, SERVICE_PROFILES["user_service"])
        df_svc = pd.DataFrame(
            {
                "timestamp": timestamps,
                "service_name": svc,
                "cpu_utilization": np.clip(prof["cpu"] + 15.0 * diurnal + rng.normal(0, 2.5, n_steps), 0, 100),
                "memory_utilization": np.clip(prof["mem"] + 6.0 * diurnal + rng.normal(0, 1.2, n_steps), 0, 100),
                "api_latency_ms": np.clip(prof["lat"] + 10.0 * diurnal + rng.normal(0, 3.0, n_steps), 1, 10000),
                "error_rate": np.clip(prof["err"] + np.abs(rng.normal(0, 0.08, n_steps)), 0, 100),
                "request_throughput": np.clip(prof["rps"] * (0.6 + 0.8 * diurnal) + rng.normal(0, 8.0, n_steps), 0, 5000),
                "db_connections": np.clip(prof["db"] * (0.7 + 0.5 * diurnal) + rng.normal(0, 4.0, n_steps), 0, 500),
                "queue_depth": np.clip(prof["queue"] * (0.7 + 0.5 * diurnal) + rng.normal(0, 3.0, n_steps), 0, 5000),
                "network_latency_ms": np.clip(prof["net"] + rng.normal(0, 1.5, n_steps), 0.5, 1000),
                "incident_type": "normal",
                "is_anomaly": 0,
                "root_cause_service": "none",
            }
        )
        frames.append(df_svc)

    by_svc = {df["service_name"].iloc[0]: df for df in frames}

    if faults is not None:
        active_faults = faults
    elif n_steps >= 600:
        active_faults = [
            MultiServiceFault("db_connection_exhaustion", "database_service", int(n_steps * 0.08), 35),
            MultiServiceFault("payment_latency_degradation", "payment_service", int(n_steps * 0.22), 35),
            MultiServiceFault("auth_service_failure", "auth_service", int(n_steps * 0.36), 30),
            MultiServiceFault("notification_queue_backlog", "notification_service", int(n_steps * 0.52), 35),
            MultiServiceFault("db_connection_exhaustion", "database_service", int(n_steps * 0.72), 30),
            MultiServiceFault("payment_latency_degradation", "payment_service", int(n_steps * 0.78), 30),
            MultiServiceFault("auth_service_failure", "auth_service", int(n_steps * 0.87), 30),
            MultiServiceFault("notification_queue_backlog", "notification_service", int(n_steps * 0.93), 30),
        ]
    else:
        active_faults = [
            MultiServiceFault("db_connection_exhaustion", "database_service", int(n_steps * 0.15), 25),
            MultiServiceFault("payment_latency_degradation", "payment_service", int(n_steps * 0.38), 25),
            MultiServiceFault("auth_service_failure", "auth_service", int(n_steps * 0.58), 20),
            MultiServiceFault("notification_queue_backlog", "notification_service", int(n_steps * 0.78), 20),
        ]

    for fault in active_faults:
        affected = _upstream_hops(topo, fault.initiating_service)
        for svc, hop in affected.items():
            s_idx = fault.start_step + hop * fault.propagation_delay_steps
            e_idx = min(n_steps, s_idx + fault.duration_steps)
            if s_idx >= n_steps or s_idx >= e_idx:
                continue
            sl = slice(s_idx, e_idx - 1)
            df_t = by_svc[svc]
            if hop == 0:
                df_t.loc[sl, "incident_type"] = fault.fault_type
                if fault.fault_type == "db_connection_exhaustion":
                    df_t.loc[sl, "db_connections"] = np.clip(df_t.loc[sl, "db_connections"] + 280 * fault.severity, 0, 500)
                elif fault.fault_type == "notification_queue_backlog":
                    df_t.loc[sl, "queue_depth"] = np.clip(df_t.loc[sl, "queue_depth"] + 800 * fault.severity, 0, 5000)
                df_t.loc[sl, "api_latency_ms"] = np.clip(df_t.loc[sl, "api_latency_ms"] + 450 * fault.severity, 1, 10000)
                df_t.loc[sl, "error_rate"] = np.clip(df_t.loc[sl, "error_rate"] + 15 * fault.severity, 0, 100)
            else:
                decay = 0.6 ** hop
                df_t.loc[sl, "incident_type"] = "cascading_symptom"
                df_t.loc[sl, "api_latency_ms"] = np.clip(df_t.loc[sl, "api_latency_ms"] + 300 * fault.severity * decay, 1, 10000)
                df_t.loc[sl, "error_rate"] = np.clip(df_t.loc[sl, "error_rate"] + 10 * fault.severity * decay, 0, 100)
            df_t.loc[sl, "is_anomaly"] = 1
            df_t.loc[sl, "root_cause_service"] = fault.initiating_service

    combined = pd.concat(by_svc.values(), ignore_index=True)
    return combined.sort_values(["timestamp", "service_name"], kind="mergesort").reset_index(drop=True)
