"""Machine-learning susceptibility models: logistic regression and random
forest, trained on (synthetic demo) historical flood-evidence labels, with
leakage-safe spatial block cross-validation and event-based hold-out, class
imbalance handling, probability calibration, and feature importances.

All metrics are computed by `evaluate_predictions` so every model -- ML or
single-feature baseline -- is scored the same way.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.model_selection import GroupKFold

FEATURE_COLUMNS = [
    "rel_elev", "hand", "twi", "flow_acc_log", "dist_water_m", "imperviousness", "slope_deg",
]


def spatial_block_ids(rows: int, cols: int, block_size_cells: int = 5) -> np.ndarray:
    """Assign every cell a coarse spatial block id (block_size_cells x
    block_size_cells cells per block). Using these as CV groups is what
    makes the cross-validation leakage-safe: a block's cells are never
    split between train and test, so the model can't "cheat" off a
    near-identical neighbouring pixel.
    """
    rr, cc = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij")
    block_r = rr // block_size_cells
    block_c = cc // block_size_cells
    n_block_cols = int(np.ceil(cols / block_size_cells))
    return (block_r * n_block_cols + block_c).astype(int)


def build_feature_table(seed: dict) -> pd.DataFrame:
    rows, cols = seed["grid"].rows, seed["grid"].cols
    block_id = spatial_block_ids(rows, cols)
    frames = []
    for event in seed["events"]:
        eid = event["id"]
        df = pd.DataFrame({
            "row": np.repeat(np.arange(rows), cols),
            "col": np.tile(np.arange(cols), rows),
            "rel_elev": seed["rel_elev"].ravel(),
            "hand": seed["hand"].ravel(),
            "twi": seed["twi"].ravel(),
            "flow_acc_log": np.log1p(seed["flow_acc"]).ravel(),
            "dist_water_m": np.clip(seed["dist_water_m"], 0, 5000).ravel(),
            "imperviousness": seed["imperviousness"].ravel(),
            "slope_deg": seed["slope"].ravel(),
            "block_id": block_id.ravel(),
            "event_id": eid,
            "label": seed["sar_labels"][eid].ravel().astype(int),
        })
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def evaluate_predictions(y_true: np.ndarray, y_score: np.ndarray) -> dict:
    """Metrics used throughout the evaluation: AUC, PR-AUC (average
    precision -- the imbalance-robust one), Brier score, and the share of
    true positives captured in the top 10/20/30% of ranked cells.
    """
    y_true = np.asarray(y_true)
    y_score = np.asarray(y_score, dtype=float)
    if y_true.sum() == 0 or y_true.sum() == len(y_true):
        return {"auc": float("nan"), "pr_auc": float("nan"), "brier": float("nan"),
                "top10_capture": float("nan"), "top20_capture": float("nan"), "top30_capture": float("nan")}

    lo, hi = y_score.min(), y_score.max()
    prob = (y_score - lo) / (hi - lo) if hi > lo else np.zeros_like(y_score)

    order = np.argsort(-y_score)
    sorted_true = y_true[order]
    n = len(y_true)
    total_pos = y_true.sum()

    def capture(pct: float) -> float:
        k = max(1, int(np.ceil(n * pct)))
        return float(sorted_true[:k].sum() / total_pos)

    return {
        "auc": float(roc_auc_score(y_true, y_score)),
        "pr_auc": float(average_precision_score(y_true, y_score)),
        "brier": float(brier_score_loss(y_true, prob)),
        "top10_capture": capture(0.10),
        "top20_capture": capture(0.20),
        "top30_capture": capture(0.30),
    }


def spatial_cv_evaluate(df: pd.DataFrame, event_id: str, model_factory, n_splits: int = 4) -> dict:
    """Leakage-safe spatial block k-fold CV, within a single event."""
    sub = df[df.event_id == event_id].reset_index(drop=True)
    X = sub[FEATURE_COLUMNS].to_numpy()
    y = sub["label"].to_numpy()
    groups = sub["block_id"].to_numpy()

    n_splits = min(n_splits, len(np.unique(groups)))
    gkf = GroupKFold(n_splits=n_splits)
    oof_score = np.zeros(len(y), dtype=float)

    for train_idx, test_idx in gkf.split(X, y, groups):
        model = model_factory()
        model.fit(X[train_idx], y[train_idx])
        oof_score[test_idx] = _positive_proba(model, X[test_idx])

    metrics = evaluate_predictions(y, oof_score)
    metrics["n_splits_used"] = n_splits
    metrics["n_cells"] = len(y)
    metrics["n_positive"] = int(y.sum())
    return metrics


def event_holdout_evaluate(df: pd.DataFrame, train_events: list[str], test_event: str, model_factory) -> dict:
    """Train on some flood events, test on a completely different,
    withheld event -- the strongest check that the model generalizes
    rather than memorizing one event's footprint.
    """
    train = df[df.event_id.isin(train_events)]
    test = df[df.event_id == test_event]

    model = model_factory()
    model.fit(train[FEATURE_COLUMNS].to_numpy(), train["label"].to_numpy())
    score = _positive_proba(model, test[FEATURE_COLUMNS].to_numpy())

    metrics = evaluate_predictions(test["label"].to_numpy(), score)
    metrics["train_events"] = train_events
    metrics["test_event"] = test_event

    if hasattr(model, "feature_importances_"):
        metrics["feature_importance"] = dict(zip(FEATURE_COLUMNS, model.feature_importances_.round(4).tolist()))
    elif hasattr(model, "coef_"):
        metrics["feature_importance"] = dict(zip(FEATURE_COLUMNS, np.abs(model.coef_[0]).round(4).tolist()))

    frac_pos, mean_pred = calibration_curve(test["label"].to_numpy(), _minmax(score), n_bins=5, strategy="quantile")
    metrics["calibration_curve"] = {"mean_predicted": mean_pred.round(4).tolist(), "fraction_positive": frac_pos.round(4).tolist()}
    return metrics


def _positive_proba(model, X) -> np.ndarray:
    if hasattr(model, "predict_proba"):
        return model.predict_proba(X)[:, 1]
    return model.decision_function(X)


def _minmax(x: np.ndarray) -> np.ndarray:
    lo, hi = x.min(), x.max()
    return (x - lo) / (hi - lo) if hi > lo else np.zeros_like(x)


def logistic_regression_factory():
    return LogisticRegression(max_iter=1000, class_weight="balanced")


def random_forest_factory():
    return RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=5,
                                   class_weight="balanced", random_state=42)
