"""Exploratory Data Analysis (EDA) and visualization module for SentinelOps.

Generates diagnostic time-series plots with highlighted incident periods,
incident distribution charts, feature correlation heatmaps, and normal vs.
incident metric comparisons using Pandas and Matplotlib.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.preprocessing.data_processor import FEATURE_COLUMNS

TIME_SERIES_METRICS: tuple[tuple[str, str, str, str], ...] = (
    ("cpu_usage", "CPU Usage Over Time", "CPU Usage (%)", "cpu_usage_over_time.png"),
    ("memory_usage", "Memory Utilization Over Time", "Memory Usage (%)", "memory_usage_over_time.png"),
    ("api_latency_ms", "API Latency Over Time", "API Latency (ms)", "api_latency_over_time.png"),
    ("db_connections", "Database Connections Over Time", "Active Connections (count)", "db_connections_over_time.png"),
    ("error_rate", "Error Rate Over Time", "Error Rate (%)", "error_rate_over_time.png"),
)


def load_telemetry(
    data_path: str | Path = "data/processed/telemetry_dataset.csv",
) -> pd.DataFrame:
    """Load processed telemetry dataset and parse timestamps."""
    path = Path(data_path)
    if not path.exists():
        raise FileNotFoundError(f"Telemetry dataset not found: {path}")
    df = pd.read_csv(path)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df.sort_values("timestamp").reset_index(drop=True)


def _get_anomaly_spans(df: pd.DataFrame) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Extract contiguous (start, end) timestamp spans where is_anomaly == 1."""
    is_anom = df["is_anomaly"].to_numpy()
    timestamps = df["timestamp"].to_numpy()
    spans: list[tuple[pd.Timestamp, pd.Timestamp]] = []

    in_span = False
    start_ts = None
    for idx, flag in enumerate(is_anom):
        if flag == 1 and not in_span:
            in_span = True
            start_ts = pd.Timestamp(timestamps[idx])
        elif flag == 0 and in_span:
            in_span = False
            spans.append((start_ts, pd.Timestamp(timestamps[idx - 1])))
    if in_span and start_ts is not None:
        spans.append((start_ts, pd.Timestamp(timestamps[-1])))
    return spans


def plot_time_series_metric(
    df: pd.DataFrame,
    column: str,
    title: str,
    ylabel: str,
    output_path: Path,
    spans: list[tuple[pd.Timestamp, pd.Timestamp]],
) -> None:
    """Plot a single telemetry metric over time with incident periods shaded."""
    fig, ax = plt.subplots(figsize=(12, 4.5), dpi=120)
    ax.plot(df["timestamp"], df[column], color="#1f77b4", linewidth=0.9, label=column)

    for i, (start, end) in enumerate(spans):
        ax.axvspan(
            start,
            end,
            color="#d62728",
            alpha=0.18,
            label="Incident Period" if i == 0 else None,
        )

    ax.set_title(title, fontsize=13, fontweight="bold")
    ax.set_xlabel("Timestamp", fontsize=10)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%m-%d %H:%M"))
    fig.autofmt_xdate(rotation=25)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper right", frameon=True)
    fig.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)


def plot_incident_distribution(df: pd.DataFrame, output_path: Path) -> None:
    """Plot bar chart of record counts per incident_type."""
    counts = df["incident_type"].value_counts()
    fig, ax = plt.subplots(figsize=(9, 4.5), dpi=120)
    colors = ["#2ca02c" if k == "normal" else "#d62728" for k in counts.index]
    bars = ax.bar(counts.index, counts.values, color=colors, edgecolor="black", linewidth=0.6)

    for bar in bars:
        height = bar.get_height()
        ax.annotate(
            f"{int(height)}",
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=9,
        )

    ax.set_title("Telemetry Record Distribution by Incident Type", fontsize=13, fontweight="bold")
    ax.set_xlabel("Incident Category", fontsize=10)
    ax.set_ylabel("Record Count (minutes)", fontsize=10)
    plt.xticks(rotation=20, ha="right")
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    fig.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)


def plot_correlation_heatmap(df: pd.DataFrame, output_path: Path) -> None:
    """Plot Pearson correlation heatmap for numeric telemetry features."""
    corr = df[list(FEATURE_COLUMNS)].corr()
    fig, ax = plt.subplots(figsize=(8.5, 7), dpi=120)
    cax = ax.imshow(corr.values, cmap="coolwarm", vmin=-1.0, vmax=1.0)
    fig.colorbar(cax, ax=ax, fraction=0.046, pad=0.04, label="Pearson r")

    labels = list(corr.columns)
    ax.set_xticks(np.arange(len(labels)))
    ax.set_yticks(np.arange(len(labels)))
    ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=9)
    ax.set_yticklabels(labels, fontsize=9)

    for i in range(len(labels)):
        for j in range(len(labels)):
            val = corr.values[i, j]
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", color="black", fontsize=8)

    ax.set_title("Telemetry Feature Correlation Heatmap", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)


def plot_normal_vs_incident_comparison(df: pd.DataFrame, output_path: Path) -> None:
    """Plot side-by-side mean comparison of key metrics for Normal vs. Incident."""
    metrics = ["cpu_usage", "memory_usage", "api_latency_ms", "db_connections", "error_rate"]
    units = ["%", "%", "ms", "count", "%"]

    normal_means = df[df["is_anomaly"] == 0][metrics].mean()
    incident_means = df[df["is_anomaly"] == 1][metrics].mean()

    fig, axes = plt.subplots(1, len(metrics), figsize=(15, 4), dpi=120)
    for ax, metric, unit in zip(axes, metrics, units):
        vals = [normal_means[metric], incident_means[metric]]
        ax.bar(["Normal", "Incident"], vals, color=["#2ca02c", "#d62728"], width=0.55)
        ax.set_title(metric, fontsize=10, fontweight="bold")
        ax.set_ylabel(f"Mean ({unit})", fontsize=9)
        ax.grid(axis="y", linestyle="--", alpha=0.4)

    fig.suptitle("Normal vs. Incident Mean Metric Comparison", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(output_path)
    plt.close(fig)


def run_exploratory_analysis(
    data_path: str | Path = "data/processed/telemetry_dataset.csv",
    figures_dir: str | Path = "reports/figures",
) -> list[Path]:
    """Generate all 8 exploratory data analysis figures."""
    df = load_telemetry(data_path)
    out_dir = Path(figures_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    spans = _get_anomaly_spans(df)
    generated: list[Path] = []

    for col, title, ylabel, filename in TIME_SERIES_METRICS:
        path = out_dir / filename
        plot_time_series_metric(df, col, title, ylabel, path, spans)
        generated.append(path)

    dist_path = out_dir / "incident_distribution.png"
    plot_incident_distribution(df, dist_path)
    generated.append(dist_path)

    corr_path = out_dir / "feature_correlation_heatmap.png"
    plot_correlation_heatmap(df, corr_path)
    generated.append(corr_path)

    comp_path = out_dir / "normal_vs_incident_comparison.png"
    plot_normal_vs_incident_comparison(df, comp_path)
    generated.append(comp_path)

    return generated


if __name__ == "__main__":
    paths = run_exploratory_analysis()
    print(f"Generated {len(paths)} figures:")
    for p in paths:
        print(f" - {p}")
