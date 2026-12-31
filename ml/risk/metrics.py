"""Scores used for validation and for the final test."""

import datetime as dt
import json
import math
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    precision_recall_curve,
    roc_auc_score,
)

from risk.config import ROOT, SEED

SMALL_GROUP = 100


def threshold_for_recall(y, p, target: float) -> float:
    """Highest threshold that still flags at least this share of at-risk students."""
    _, recall, thresholds = precision_recall_curve(y, p)
    return float(thresholds[recall[:-1] >= target].max())


def at_threshold(y, p, threshold: float) -> dict:
    y, flagged = np.asarray(y) == 1, np.asarray(p) >= threshold
    hit, wrong = int((flagged & y).sum()), int((flagged & ~y).sum())
    missed, clear = int((~flagged & y).sum()), int((~flagged & ~y).sum())

    def share(part: int, whole: int) -> float | None:
        return round(part / whole, 4) if whole else None

    return {
        "threshold": round(threshold, 4),
        "precision": share(hit, hit + wrong),
        "recall": share(hit, hit + missed),
        "false_positive_rate": share(wrong, wrong + clear),
        "flagged_share": share(hit + wrong, len(y)),
        "counts": {
            "true_positive": hit,
            "false_positive": wrong,
            "false_negative": missed,
            "true_negative": clear,
        },
    }


def calibration(y, p, bins: int = 10) -> dict:
    """Do 30 in 100 students with a score of 0.30 really fail or withdraw?"""
    y, p = np.asarray(y, dtype=float), np.asarray(p, dtype=float)
    table = pd.DataFrame({"y": y, "p": p, "bin": pd.qcut(p, bins, labels=False, duplicates="drop")})
    groups = table.groupby("bin").agg(
        predicted=("p", "mean"), actual=("y", "mean"), n=("y", "size")
    )
    gap = (groups["predicted"] - groups["actual"]).abs()
    inside = np.clip(p, 1e-6, 1 - 1e-6)
    logit = np.log(inside / (1 - inside)).reshape(-1, 1)
    slope = LogisticRegression(C=np.inf).fit(logit, y).coef_[0, 0]
    return {
        "brier": round(float(brier_score_loss(y, p)), 4),
        "expected_calibration_error": round(float((gap * groups["n"]).sum() / len(y)), 4),
        "mean_predicted": round(float(p.mean()), 4),
        "actual_rate": round(float(y.mean()), 4),
        "slope": round(float(slope), 3),
        "bins": groups.round(4).to_dict("records"),
    }


def ranking(y, p) -> dict:
    return {
        "roc_auc": round(float(roc_auc_score(y, p)), 4),
        "pr_auc": round(float(average_precision_score(y, p)), 4),
    }


def bootstrap_ci(y, p, students, repeats: int = 1000) -> dict:
    """95% interval. Whole students are drawn, because some take two courses."""
    y, p = np.asarray(y), np.asarray(p)
    rows = list(pd.Series(np.arange(len(y))).groupby(np.asarray(students)).indices.values())
    rng = np.random.default_rng(SEED)
    scores = {"roc_auc": [], "pr_auc": []}
    for _ in range(repeats):
        pick = np.concatenate([rows[i] for i in rng.integers(0, len(rows), len(rows))])
        scores["roc_auc"].append(roc_auc_score(y[pick], p[pick]))
        scores["pr_auc"].append(average_precision_score(y[pick], p[pick]))
    return {
        name: [round(float(v), 4) for v in np.percentile(values, [2.5, 97.5])]
        for name, values in scores.items()
    } | {"repeats": repeats}


def by_group(frame: pd.DataFrame, columns: list[str], threshold: float) -> dict:
    """Errors for each group. frame needs y, p and the group columns."""
    result = {}
    for column in columns:
        result[column] = {}
        for value, part in frame.groupby(frame[column].fillna("not recorded")):
            both = part["y"].nunique() == 2
            line = at_threshold(part["y"], part["p"], threshold)
            result[column][str(value)] = {
                "n": len(part),
                "small_group": len(part) < SMALL_GROUP,
                "actual_rate": round(float(part["y"].mean()), 4),
                "mean_predicted": round(float(part["p"].mean()), 4),
                "roc_auc": ranking(part["y"], part["p"])["roc_auc"] if both else None,
                **{k: line[k] for k in ("recall", "false_positive_rate", "precision")},
            }
    return result


def provenance(command: str) -> dict:
    def git(*args: str) -> str:
        done = subprocess.run(  # noqa: S603
            ["git", *args],  # noqa: S607
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
        return done.stdout.strip()

    return {
        "date": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "commit": git("rev-parse", "HEAD"),
        "uncommitted_code": bool(git("status", "--porcelain", "--", "ml", "evals", "data")),
        "command": command,
    }


def without_nan(value):
    """JSON has no NaN. A number that does not exist becomes null."""
    if isinstance(value, dict):
        return {key: without_nan(item) for key, item in value.items()}
    if isinstance(value, list):
        return [without_nan(item) for item in value]
    return None if isinstance(value, float) and math.isnan(value) else value


def write_json(path: Path, content: dict) -> None:
    text = json.dumps(without_nan(content), indent=2, allow_nan=False)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text + "\n", encoding="utf-8", newline="\n")
