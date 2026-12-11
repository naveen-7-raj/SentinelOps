"""Training pipeline for SentinelOps anomaly detection and incident classification.

Trains:
1. Isolation Forest (unsupervised anomaly detection, fit on X_train only, no labels)
2. Random Forest Classifier (supervised multi-class incident_type)
3. XGBoost Classifier (supervised multi-class incident_type, tree_method='hist')

Selects the best supervised model using validation Macro F1, then evaluates on test.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

from src.models.evaluate_models import (
    evaluate_isolation_forest,
    evaluate_supervised_classifier,
    save_confusion_matrix_plot,
)
from src.models.model_utils import (
    encode_labels,
    fit_training_preprocessor,
    load_feature_columns,
    load_split_data,
    save_artifact,
    transform_features,
)

DEFAULT_SEED: int = 42
IF_CONTAMINATION: float = 0.08


def train_and_evaluate(
    processed_dir: str | Path = "data/processed",
    models_dir: str | Path = "models",
    reports_dir: str | Path = "reports",
    seed: int = DEFAULT_SEED,
) -> dict[str, Any]:
    """Execute full CPU-friendly training, validation selection, and test evaluation."""
    proc_path = Path(processed_dir)
    mod_path = Path(models_dir)
    rep_path = Path(reports_dir)
    mod_path.mkdir(parents=True, exist_ok=True)
    rep_path.mkdir(parents=True, exist_ok=True)

    feature_cols = load_feature_columns(proc_path / "feature_columns.json")
    X_train, y_train_inc, y_train_anom = load_split_data(proc_path / "train.csv", feature_cols)
    X_val, y_val_inc, y_val_anom = load_split_data(proc_path / "validation.csv", feature_cols)
    X_test, y_test_inc, y_test_anom = load_split_data(proc_path / "test.csv", feature_cols)

    imputer, scaler, X_train_scaled = fit_training_preprocessor(X_train)
    X_val_scaled = transform_features(X_val, imputer, scaler)
    X_test_scaled = transform_features(X_test, imputer, scaler)

    encoder, y_train_enc, y_val_enc, y_test_enc = encode_labels(y_train_inc, y_val_inc, y_test_inc)
    class_names = list(encoder.classes_)

    # 0. DummyClassifier Baseline (majority class)
    dummy_clf = DummyClassifier(strategy="most_frequent", random_state=seed)
    dummy_clf.fit(X_train_scaled, y_train_enc)
    dummy_val_metrics = evaluate_supervised_classifier(y_val_enc, dummy_clf.predict(X_val_scaled), class_names)
    dummy_test_metrics = evaluate_supervised_classifier(y_test_enc, dummy_clf.predict(X_test_scaled), class_names)

    # 1. Isolation Forest (unsupervised: NO labels used during fitting)
    iso_forest = IsolationForest(
        n_estimators=150,
        contamination=IF_CONTAMINATION,
        random_state=seed,
        n_jobs=-1,
    )
    iso_forest.fit(X_train_scaled)
    if_val_metrics = evaluate_isolation_forest(y_val_anom.to_numpy(), iso_forest.predict(X_val_scaled))
    if_test_metrics = evaluate_isolation_forest(y_test_anom.to_numpy(), iso_forest.predict(X_test_scaled))

    # 2. Random Forest Classifier (supervised)
    rf_clf = RandomForestClassifier(
        n_estimators=150,
        max_depth=16,
        class_weight="balanced",
        random_state=seed,
        n_jobs=-1,
    )
    rf_clf.fit(X_train_scaled, y_train_enc)
    rf_val_metrics = evaluate_supervised_classifier(y_val_enc, rf_clf.predict(X_val_scaled), class_names)
    rf_test_metrics = evaluate_supervised_classifier(y_test_enc, rf_clf.predict(X_test_scaled), class_names)

    # 3. XGBoost Classifier (supervised, CPU-friendly hist, validation-only tuning)
    sample_weights = compute_sample_weight(class_weight="balanced", y=y_train_enc)
    xgb_grid = [
        {"max_depth": 4, "learning_rate": 0.05, "n_estimators": 150},
        {"max_depth": 6, "learning_rate": 0.1, "n_estimators": 150},
        {"max_depth": 4, "learning_rate": 0.1, "n_estimators": 200},
        {"max_depth": 8, "learning_rate": 0.05, "n_estimators": 200},
    ]
    xgb_clf = None
    xgb_val_metrics: dict[str, Any] = {}
    best_xgb_params: dict[str, Any] = {}
    for params in xgb_grid:
        cand = XGBClassifier(
            **params,
            tree_method="hist",
            random_state=seed,
            n_jobs=-1,
            eval_metric="mlogloss",
        )
        cand.fit(X_train_scaled, y_train_enc, sample_weight=sample_weights)
        cand_val = evaluate_supervised_classifier(y_val_enc, cand.predict(X_val_scaled), class_names)
        if not xgb_val_metrics or cand_val["macro_f1"] > xgb_val_metrics["macro_f1"]:
            xgb_clf = cand
            xgb_val_metrics = cand_val
            best_xgb_params = params

    assert xgb_clf is not None
    xgb_test_metrics = evaluate_supervised_classifier(y_test_enc, xgb_clf.predict(X_test_scaled), class_names)

    # Select best supervised model using validation Macro F1
    if xgb_val_metrics["macro_f1"] >= rf_val_metrics["macro_f1"]:
        selected_model = "xgboost_classifier"
        selection_reason = (
            f"Higher or equal validation Macro F1 ({xgb_val_metrics['macro_f1']:.4f} "
            f"vs Random Forest {rf_val_metrics['macro_f1']:.4f})."
        )
    else:
        selected_model = "random_forest"
        selection_reason = (
            f"Higher validation Macro F1 ({rf_val_metrics['macro_f1']:.4f} "
            f"vs XGBoost {xgb_val_metrics['macro_f1']:.4f})."
        )

    # Save model artifacts
    save_artifact({"model": iso_forest, "imputer": imputer, "scaler": scaler}, mod_path / "isolation_forest.joblib")
    save_artifact(
        {"model": rf_clf, "imputer": imputer, "scaler": scaler, "label_encoder": encoder},
        mod_path / "random_forest.joblib",
    )
    save_artifact(
        {"model": xgb_clf, "imputer": imputer, "scaler": scaler, "label_encoder": encoder},
        mod_path / "xgboost_classifier.joblib",
    )

    # Save reports
    comparison_df = pd.DataFrame(
        [
            {
                "model": "dummy_most_frequent",
                "val_accuracy": dummy_val_metrics["accuracy"],
                "val_macro_f1": dummy_val_metrics["macro_f1"],
                "val_weighted_f1": dummy_val_metrics["weighted_f1"],
                "test_accuracy": dummy_test_metrics["accuracy"],
                "test_macro_f1": dummy_test_metrics["macro_f1"],
                "test_weighted_f1": dummy_test_metrics["weighted_f1"],
            },
            {
                "model": "random_forest",
                "val_accuracy": rf_val_metrics["accuracy"],
                "val_macro_f1": rf_val_metrics["macro_f1"],
                "val_weighted_f1": rf_val_metrics["weighted_f1"],
                "test_accuracy": rf_test_metrics["accuracy"],
                "test_macro_f1": rf_test_metrics["macro_f1"],
                "test_weighted_f1": rf_test_metrics["weighted_f1"],
            },
            {
                "model": "xgboost_classifier",
                "val_accuracy": xgb_val_metrics["accuracy"],
                "val_macro_f1": xgb_val_metrics["macro_f1"],
                "val_weighted_f1": xgb_val_metrics["weighted_f1"],
                "test_accuracy": xgb_test_metrics["accuracy"],
                "test_macro_f1": xgb_test_metrics["macro_f1"],
                "test_weighted_f1": xgb_test_metrics["weighted_f1"],
            },
        ]
    )
    comparison_df.to_csv(rep_path / "model_comparison.csv", index=False)

    (rep_path / "isolation_forest_evaluation.json").write_text(
        json.dumps({"validation": if_val_metrics, "test": if_test_metrics}, indent=2),
        encoding="utf-8",
    )

    save_confusion_matrix_plot(
        rf_test_metrics["confusion_matrix"],
        class_names,
        "Random Forest — Test Confusion Matrix",
        rep_path / "confusion_matrix_random_forest.png",
    )
    save_confusion_matrix_plot(
        xgb_test_metrics["confusion_matrix"],
        class_names,
        "XGBoost — Test Confusion Matrix",
        rep_path / "confusion_matrix_xgboost.png",
    )

    metadata: dict[str, Any] = {
        "training_timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "random_seed": seed,
        "feature_columns": feature_cols,
        "row_counts": {"train": len(X_train), "validation": len(X_val), "test": len(X_test)},
        "hyperparameters": {
            "isolation_forest": {"n_estimators": 150, "contamination": IF_CONTAMINATION},
            "random_forest": {"n_estimators": 150, "max_depth": 16, "class_weight": "balanced"},
            "xgboost_classifier": {**best_xgb_params, "tree_method": "hist"},
        },
        "validation_metrics": {
            "dummy_most_frequent": dummy_val_metrics,
            "isolation_forest": if_val_metrics,
            "random_forest": rf_val_metrics,
            "xgboost_classifier": xgb_val_metrics,
        },
        "test_metrics": {
            "dummy_most_frequent": dummy_test_metrics,
            "isolation_forest": if_test_metrics,
            "random_forest": rf_test_metrics,
            "xgboost_classifier": xgb_test_metrics,
        },
        "selected_supervised_model": selected_model,
        "selection_reason": selection_reason,
        "global_feature_importance": sorted(
            [
                {"feature": f, "importance": round(float(imp), 4)}
                for f, imp in zip(
                    feature_cols,
                    (rf_clf if selected_model == "random_forest" else xgb_clf).feature_importances_,
                )
            ],
            key=lambda x: x["importance"],
            reverse=True,
        ),
    }
    (mod_path / "model_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


if __name__ == "__main__":
    result = train_and_evaluate()
    print(f"Selected supervised model: {result['selected_supervised_model']}")
    print(f"Reason: {result['selection_reason']}")
