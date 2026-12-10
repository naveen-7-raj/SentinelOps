"""Model evaluation utilities for SentinelOps anomaly detection and classification."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)


def evaluate_supervised_classifier(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    class_names: list[str],
) -> dict[str, Any]:
    """Compute multi-class classification metrics and confusion matrix."""
    cm = confusion_matrix(y_true, y_pred, labels=list(range(len(class_names))))
    per_class = classification_report(
        y_true,
        y_pred,
        labels=list(range(len(class_names))),
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision_macro": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall_macro": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "confusion_matrix": cm.tolist(),
        "per_class_report": per_class,
    }


def evaluate_isolation_forest(
    y_true_anomaly: np.ndarray,
    raw_if_preds: np.ndarray,
) -> dict[str, Any]:
    """Evaluate Isolation Forest predictions (-1=anomaly, 1=normal) against is_anomaly."""
    y_pred_anomaly = np.where(raw_if_preds == -1, 1, 0)
    cm = confusion_matrix(y_true_anomaly, y_pred_anomaly, labels=[0, 1])
    return {
        "precision": float(precision_score(y_true_anomaly, y_pred_anomaly, zero_division=0)),
        "recall": float(recall_score(y_true_anomaly, y_pred_anomaly, zero_division=0)),
        "f1_score": float(f1_score(y_true_anomaly, y_pred_anomaly, zero_division=0)),
        "anomaly_detection_rate": float(np.mean(y_pred_anomaly)),
        "confusion_matrix": cm.tolist(),
    }


def save_confusion_matrix_plot(
    cm: list[list[int]] | np.ndarray,
    class_names: list[str],
    title: str,
    output_path: str | Path,
) -> Path:
    """Save a labeled confusion matrix heatmap using Matplotlib."""
    cm_arr = np.asarray(cm)
    fig, ax = plt.subplots(figsize=(8, 6.5), dpi=120)
    im = ax.imshow(cm_arr, interpolation="nearest", cmap="Blues")
    fig.colorbar(im, ax=ax)

    ax.set(
        xticks=np.arange(len(class_names)),
        yticks=np.arange(len(class_names)),
        xticklabels=class_names,
        yticklabels=class_names,
        title=title,
        ylabel="True Label",
        xlabel="Predicted Label",
    )
    plt.setp(ax.get_xticklabels(), rotation=30, ha="right")

    thresh = cm_arr.max() / 2.0 if cm_arr.size > 0 else 0.0
    for i in range(cm_arr.shape[0]):
        for j in range(cm_arr.shape[1]):
            ax.text(
                j,
                i,
                format(int(cm_arr[i, j]), "d"),
                ha="center",
                va="center",
                color="white" if cm_arr[i, j] > thresh else "black",
            )

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out
