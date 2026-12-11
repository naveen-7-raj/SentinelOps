"""Experimental multi-service ML training and evaluation for SentinelOps v0.3.0."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from xgboost import XGBClassifier

from src.models.evaluate_models import evaluate_supervised_classifier
from src.models.multi_service_features import (
    ALL_MULTI_SERVICE_FEATURES,
    build_multi_service_features,
)
from src.simulation.multi_service_simulator import generate_multi_service_telemetry


def validate_split_coverage(
    train_df: pd.DataFrame,
    val_df: pd.DataFrame,
    test_df: pd.DataFrame,
) -> dict[str, dict[str, int]]:
    """Ensure train, validation, and test splits each contain multiple classes."""
    distributions: dict[str, dict[str, int]] = {}
    for name, part in (("train", train_df), ("validation", val_df), ("test", test_df)):
        counts = {str(k): int(v) for k, v in part["incident_type"].value_counts().items()}
        if len(counts) < 2:
            raise ValueError(f"Split '{name}' has only {len(counts)} class(es): {counts}")
        distributions[name] = counts
    return distributions


def train_multi_service_models(
    n_steps: int = 900,
    seed: int = 42,
    output_dir: str | Path = "models/multi_service",
) -> dict[str, Any]:
    """Train and evaluate multi-service incident classifiers chronologically."""
    start = time.perf_counter()
    df = generate_multi_service_telemetry(n_steps=n_steps, seed=seed)

    # Chronological 70/15/15 split by unique timestamps
    unique_ts = df["timestamp"].sort_values().unique()
    t_end = unique_ts[int(len(unique_ts) * 0.70)]
    v_end = unique_ts[int(len(unique_ts) * 0.85)]

    train_raw = df[df["timestamp"] < t_end].copy()
    val_raw = df[(df["timestamp"] >= t_end) & (df["timestamp"] < v_end)].copy()
    test_raw = df[df["timestamp"] >= v_end].copy()

    split_distributions = validate_split_coverage(train_raw, val_raw, test_raw)

    # Compute causal features independently per split
    train_df = build_multi_service_features(train_raw)
    val_df = build_multi_service_features(val_raw)
    test_df = build_multi_service_features(test_raw)

    feature_cols = list(ALL_MULTI_SERVICE_FEATURES)
    X_train = train_df[feature_cols]
    X_val = val_df[feature_cols]
    X_test = test_df[feature_cols]

    imputer = SimpleImputer(strategy="median")
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(imputer.fit_transform(X_train))
    X_val_s = scaler.transform(imputer.transform(X_val))
    X_test_s = scaler.transform(imputer.transform(X_test))

    encoder = LabelEncoder()
    y_train = encoder.fit_transform(train_df["incident_type"].astype(str))
    # Filter val/test to classes seen in train if any unseen appear in short runs
    known = set(encoder.classes_)
    val_mask = val_df["incident_type"].isin(known)
    test_mask = test_df["incident_type"].isin(known)
    y_val = encoder.transform(val_df.loc[val_mask, "incident_type"].astype(str))
    y_test = encoder.transform(test_df.loc[test_mask, "incident_type"].astype(str))
    X_val_s = X_val_s[val_mask.to_numpy()]
    X_test_s = X_test_s[test_mask.to_numpy()]
    class_names = list(encoder.classes_)

    dummy = DummyClassifier(strategy="most_frequent", random_state=seed).fit(X_train_s, y_train)
    rf = RandomForestClassifier(
        n_estimators=120, max_depth=14, class_weight="balanced", random_state=seed, n_jobs=-1
    ).fit(X_train_s, y_train)
    sw = compute_sample_weight(class_weight="balanced", y=y_train)
    xgb = XGBClassifier(
        n_estimators=120, max_depth=5, learning_rate=0.1, tree_method="hist",
        random_state=seed, n_jobs=-1, eval_metric="mlogloss",
    ).fit(X_train_s, y_train, sample_weight=sw)

    results = {
        "dummy": {
            "val": evaluate_supervised_classifier(y_val, dummy.predict(X_val_s), class_names),
            "test": evaluate_supervised_classifier(y_test, dummy.predict(X_test_s), class_names),
        },
        "random_forest": {
            "val": evaluate_supervised_classifier(y_val, rf.predict(X_val_s), class_names),
            "test": evaluate_supervised_classifier(y_test, rf.predict(X_test_s), class_names),
        },
        "xgboost": {
            "val": evaluate_supervised_classifier(y_val, xgb.predict(X_val_s), class_names),
            "test": evaluate_supervised_classifier(y_test, xgb.predict(X_test_s), class_names),
        },
    }

    selected = "random_forest" if results["random_forest"]["val"]["macro_f1"] >= results["xgboost"]["val"]["macro_f1"] else "xgboost"
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"model": rf if selected == "random_forest" else xgb, "imputer": imputer, "scaler": scaler, "label_encoder": encoder},
        out_path / "multi_service_classifier.joblib",
    )
    summary = {
        "selected_model": selected,
        "feature_count": len(feature_cols),
        "feature_columns": feature_cols,
        "row_counts": {"train": len(train_df), "validation": len(val_df), "test": len(test_df)},
        "class_distributions": split_distributions,
        "duration_sec": round(time.perf_counter() - start, 2),
        "metrics": {
            k: {
                "val_macro_f1": round(v["val"]["macro_f1"], 4),
                "val_weighted_f1": round(v["val"]["weighted_f1"], 4),
                "test_macro_f1": round(v["test"]["macro_f1"], 4),
                "test_weighted_f1": round(v["test"]["weighted_f1"], 4),
            }
            for k, v in results.items()
        },
    }
    (out_path / "multi_service_metadata.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(train_multi_service_models(), indent=2))
