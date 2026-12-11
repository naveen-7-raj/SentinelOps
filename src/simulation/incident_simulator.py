"""Realistic system incident simulation engine for SentinelOps.

Generates synthetic infrastructure telemetry time-series data with natural
diurnal variations, noise, and multi-phase incident scenarios (ramp-up,
sustained impact, and recovery).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

INCIDENT_TYPES: tuple[str, ...] = (
    "normal",
    "cpu_spike",
    "memory_leak",
    "db_connection_exhaustion",
    "api_latency_degradation",
    "error_rate_spike",
)

METRIC_BOUNDS: dict[str, tuple[float, float]] = {
    "cpu_usage": (0.0, 100.0),
    "memory_usage": (0.0, 100.0),
    "api_latency_ms": (1.0, 10000.0),
    "error_rate": (0.0, 100.0),
    "db_connections": (0.0, 500.0),
    "request_rate": (0.0, 5000.0),
    "disk_usage": (0.0, 100.0),
    "network_io": (0.0, 2000.0),
}

TELEMETRY_COLUMNS: list[str] = [
    "timestamp",
    "cpu_usage",
    "memory_usage",
    "api_latency_ms",
    "error_rate",
    "db_connections",
    "request_rate",
    "disk_usage",
    "network_io",
    "incident_type",
    "is_anomaly",
]


@dataclass(frozen=True)
class IncidentWindow:
    """Represents a scheduled incident window in the telemetry timeline."""

    incident_id: str
    incident_type: str
    start_idx: int
    end_idx: int
    severity: float
    description: str


def _smooth_envelope(
    length: int,
    ramp_up_frac: float = 0.25,
    recovery_frac: float = 0.25,
) -> np.ndarray:
    """Create a smooth [0, 1] envelope with ramp-up, plateau, and recovery."""
    if length <= 0:
        raise ValueError("Envelope length must be positive.")
    ramp_up = max(1, int(length * ramp_up_frac))
    recovery = max(1, int(length * recovery_frac))
    if ramp_up + recovery > length:
        ramp_up = length // 2
        recovery = length - ramp_up

    envelope = np.ones(length, dtype=float)
    envelope[:ramp_up] = np.linspace(0.0, 1.0, ramp_up, endpoint=True)
    if recovery > 0:
        envelope[-recovery:] = np.linspace(1.0, 0.0, recovery, endpoint=True)
    return envelope


def _ar1_noise(
    rng: np.random.Generator,
    n: int,
    std: float,
    phi: float = 0.7,
) -> np.ndarray:
    """Generate autocorrelated AR(1) Gaussian noise for realistic time series."""
    noise = np.zeros(n, dtype=float)
    innovation_std = std * np.sqrt(max(1e-6, 1.0 - phi**2))
    innovations = rng.normal(0.0, innovation_std, size=n)
    for i in range(1, n):
        noise[i] = phi * noise[i - 1] + innovations[i]
    return noise


def generate_baseline_telemetry(
    n_records: int,
    start_time: str | pd.Timestamp = "2026-01-01 00:00:00",
    freq: str = "1min",
    seed: int = 42,
) -> pd.DataFrame:
    """Generate normal baseline infrastructure telemetry with diurnal patterns."""
    if n_records < 100:
        raise ValueError("n_records must be at least 100.")

    rng = np.random.default_rng(seed)
    timestamps = pd.date_range(start=pd.Timestamp(start_time), periods=n_records, freq=freq)

    # Diurnal cycle (24-hour period assuming 1-minute intervals = 1440 steps/day)
    minutes = np.arange(n_records, dtype=float)
    diurnal = 0.5 * (1.0 + np.sin(2.0 * np.pi * (minutes - 360.0) / 1440.0))

    request_rate = 120.0 + 180.0 * diurnal + _ar1_noise(rng, n_records, std=12.0)
    cpu_usage = 22.0 + 28.0 * diurnal + _ar1_noise(rng, n_records, std=3.5)
    memory_usage = 42.0 + 8.0 * diurnal + _ar1_noise(rng, n_records, std=1.8)
    api_latency_ms = 35.0 + 18.0 * diurnal + _ar1_noise(rng, n_records, std=4.0)
    error_rate = 0.25 + 0.15 * diurnal + np.abs(_ar1_noise(rng, n_records, std=0.08))
    db_connections = 45.0 + 65.0 * diurnal + _ar1_noise(rng, n_records, std=5.0)
    disk_usage = 52.0 + np.linspace(0.0, 2.5, n_records) + _ar1_noise(rng, n_records, std=0.2)
    network_io = 30.0 + 45.0 * diurnal + _ar1_noise(rng, n_records, std=4.5)

    df = pd.DataFrame(
        {
            "timestamp": timestamps,
            "cpu_usage": cpu_usage,
            "memory_usage": memory_usage,
            "api_latency_ms": api_latency_ms,
            "error_rate": error_rate,
            "db_connections": db_connections,
            "request_rate": request_rate,
            "disk_usage": disk_usage,
            "network_io": network_io,
            "incident_type": "normal",
            "is_anomaly": 0,
        }
    )
    return _clamp_metrics(df)


def _apply_cpu_spike(
    df: pd.DataFrame, idx: slice, env: np.ndarray, severity: float, rng: np.random.Generator
) -> None:
    n = len(env)
    df.loc[idx, "cpu_usage"] += (48.0 * severity) * env + rng.normal(0.0, 2.0, n)
    df.loc[idx, "api_latency_ms"] += (140.0 * severity) * env + rng.normal(0.0, 8.0, n)


def _apply_memory_leak(
    df: pd.DataFrame, idx: slice, env: np.ndarray, severity: float, rng: np.random.Generator
) -> None:
    n = len(env)
    # Memory leak climbs steadily then drops sharply on service restart
    ramp = np.linspace(0.0, 1.0, n)
    recovery_len = max(1, int(n * 0.1))
    ramp[-recovery_len:] = np.linspace(1.0, 0.0, recovery_len)
    df.loc[idx, "memory_usage"] += (46.0 * severity) * ramp + rng.normal(0.0, 0.8, n)
    df.loc[idx, "api_latency_ms"] += (80.0 * severity) * ramp


def _apply_db_exhaustion(
    df: pd.DataFrame, idx: slice, env: np.ndarray, severity: float, rng: np.random.Generator
) -> None:
    n = len(env)
    df.loc[idx, "db_connections"] += (360.0 * severity) * env + rng.normal(0.0, 8.0, n)
    df.loc[idx, "api_latency_ms"] += (650.0 * severity) * env + rng.normal(0.0, 25.0, n)
    df.loc[idx, "error_rate"] += (18.0 * severity) * env + np.abs(rng.normal(0.0, 1.2, n))


def _apply_api_latency(
    df: pd.DataFrame, idx: slice, env: np.ndarray, severity: float, rng: np.random.Generator
) -> None:
    n = len(env)
    df.loc[idx, "api_latency_ms"] += (1200.0 * severity) * env + rng.normal(0.0, 45.0, n)
    df.loc[idx, "db_connections"] += (50.0 * severity) * env
    df.loc[idx, "error_rate"] += (4.5 * severity) * env


def _apply_error_spike(
    df: pd.DataFrame, idx: slice, env: np.ndarray, severity: float, rng: np.random.Generator
) -> None:
    n = len(env)
    df.loc[idx, "error_rate"] += (28.0 * severity) * env + np.abs(rng.normal(0.0, 1.5, n))
    df.loc[idx, "request_rate"] -= (35.0 * severity) * env


_SCENARIO_HANDLERS: dict[
    str, Callable[[pd.DataFrame, slice, np.ndarray, float, np.random.Generator], None]
] = {
    "cpu_spike": _apply_cpu_spike,
    "memory_leak": _apply_memory_leak,
    "db_connection_exhaustion": _apply_db_exhaustion,
    "api_latency_degradation": _apply_api_latency,
    "error_rate_spike": _apply_error_spike,
}

_SCENARIO_DESCRIPTIONS: dict[str, str] = {
    "cpu_spike": "Runaway compute workload causing sustained CPU saturation.",
    "memory_leak": "Gradual memory exhaustion followed by service restart recovery.",
    "db_connection_exhaustion": "Connection pool saturation causing timeouts and elevated latency.",
    "api_latency_degradation": "Downstream bottleneck causing severe API response latency.",
    "error_rate_spike": "Sudden surge in HTTP 5xx error rate due to service failure.",
}


def schedule_incidents(n_records: int, seed: int = 42) -> list[IncidentWindow]:
    """Create non-overlapping incident windows distributed across the timeline."""
    rng = np.random.default_rng(seed + 1)
    scenario_sequence = [
        "cpu_spike",
        "memory_leak",
        "db_connection_exhaustion",
        "api_latency_degradation",
        "error_rate_spike",
        "cpu_spike",
        "api_latency_degradation",
        "db_connection_exhaustion",
        "cpu_spike",
        "error_rate_spike",
    ]
    n_incidents = len(scenario_sequence)
    slot_size = n_records // n_incidents
    windows: list[IncidentWindow] = []

    for i, inc_type in enumerate(scenario_sequence):
        slot_start = i * slot_size + slot_size // 2
        duration = int(rng.integers(low=45, high=min(120, max(46, slot_size - 20))))
        start_idx = max(20, min(slot_start, n_records - duration - 20))
        end_idx = start_idx + duration
        severity = float(np.round(rng.uniform(0.75, 1.0), 2))
        windows.append(
            IncidentWindow(
                incident_id=f"INC-{i + 1:03d}",
                incident_type=inc_type,
                start_idx=start_idx,
                end_idx=end_idx,
                severity=severity,
                description=_SCENARIO_DESCRIPTIONS[inc_type],
            )
        )
    return windows


def inject_incidents(
    df: pd.DataFrame,
    windows: list[IncidentWindow],
    seed: int = 42,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Inject scheduled incident scenarios into baseline telemetry."""
    rng = np.random.default_rng(seed + 2)
    result = df.copy()
    result["db_connections"] = result["db_connections"].astype(float)
    metadata_rows: list[dict[str, object]] = []

    for win in windows:
        if win.incident_type not in _SCENARIO_HANDLERS:
            raise ValueError(f"Unsupported incident type: {win.incident_type}")
        if win.start_idx < 0 or win.end_idx > len(result) or win.start_idx >= win.end_idx:
            raise ValueError(f"Invalid incident window bounds: {win}")

        length = win.end_idx - win.start_idx
        env = _smooth_envelope(length)
        idx = slice(win.start_idx, win.end_idx - 1)

        handler = _SCENARIO_HANDLERS[win.incident_type]
        handler(result, idx, env, win.severity, rng)

        result.loc[idx, "incident_type"] = win.incident_type
        result.loc[idx, "is_anomaly"] = 1

        metadata_rows.append(
            {
                "incident_id": win.incident_id,
                "incident_type": win.incident_type,
                "start_timestamp": result.loc[win.start_idx, "timestamp"],
                "end_timestamp": result.loc[win.end_idx - 1, "timestamp"],
                "duration_minutes": length,
                "peak_severity": win.severity,
                "description": win.description,
            }
        )

    result = _clamp_metrics(result)
    metadata_df = pd.DataFrame(metadata_rows)
    return result, metadata_df


def _clamp_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Clamp numeric telemetry metrics to physically valid bounds."""
    out = df.copy()
    for col, (low, high) in METRIC_BOUNDS.items():
        out[col] = np.clip(out[col], low, high)
    out["db_connections"] = np.round(out["db_connections"]).astype(int)
    for col in ("cpu_usage", "memory_usage", "api_latency_ms", "error_rate", "request_rate", "disk_usage", "network_io"):
        out[col] = np.round(out[col], 2)
    return out


def validate_telemetry(df: pd.DataFrame) -> None:
    """Validate generated telemetry DataFrame for schema, ordering, and bounds."""
    if list(df.columns) != TELEMETRY_COLUMNS:
        raise ValueError(f"Unexpected columns: {list(df.columns)}")
    if df.isna().any().any():
        raise ValueError("Telemetry data contains NaN values.")
    if not df["timestamp"].is_monotonic_increasing:
        raise ValueError("Timestamps must be chronologically ordered.")
    if not set(df["incident_type"].unique()).issubset(set(INCIDENT_TYPES)):
        raise ValueError("Telemetry contains unknown incident_type values.")
    if not set(df["is_anomaly"].unique()).issubset({0, 1}):
        raise ValueError("is_anomaly must contain only 0 and 1.")

    for col, (low, high) in METRIC_BOUNDS.items():
        if (df[col] < low).any() or (df[col] > high).any():
            raise ValueError(f"Column '{col}' has values outside [{low}, {high}].")


def run_simulation(
    n_records: int = 5500,
    seed: int = 42,
    output_dir: str | Path = "data/raw",
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run the full telemetry simulation and save CSV outputs."""
    baseline = generate_baseline_telemetry(n_records=n_records, seed=seed)
    windows = schedule_incidents(n_records=n_records, seed=seed)
    telemetry_df, metadata_df = inject_incidents(baseline, windows, seed=seed)
    validate_telemetry(telemetry_df)

    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    telemetry_df.to_csv(out_path / "system_telemetry.csv", index=False)
    metadata_df.to_csv(out_path / "incident_metadata.csv", index=False)
    return telemetry_df, metadata_df


if __name__ == "__main__":
    telemetry, metadata = run_simulation()
    print(f"Generated {len(telemetry)} telemetry records and {len(metadata)} incident windows.")
    print("\nIncident distribution:")
    print(telemetry["incident_type"].value_counts())
    print("\nSample rows:")
    print(telemetry.head(5).to_string(index=False))
