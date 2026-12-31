"""Charts for the final test, in the EduNest colours."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

INK, PAPER, BRICK, MUTED, RULE = "#14213D", "#FAF8F3", "#B5452F", "#5B6274", "#DDD8CC"
BLUE = "#2F5DA8"  # ink navy is too dark to tell apart from text when two series are shown
LABELS = {
    "clicks_total": "Total clicks",
    "clicks_rank": "Clicks compared with the course",
    "clicks_before_start": "Clicks before the course began",
    "clicks_last_14": "Clicks in the last 14 days",
    "clicks_change": "Change in clicks",
    "active_days": "Active days",
    "active_days_last_14": "Active days in the last 14",
    "days_inactive": "Days since last activity",
    "work_due": "Work due so far",
    "work_missing": "Missing work",
    "work_missing_share": "Share of work missing",
    "work_late": "Late work",
    "days_early": "Days handed in early",
    "scores_known": "Scores known so far",
    "score_mean": "Average score",
    "score_last": "Latest score",
}


def _axes(title: str, xlabel: str, ylabel: str, size=(5.6, 5.0)):
    figure, axes = plt.subplots(figsize=size, facecolor=PAPER, layout="constrained")
    axes.set_facecolor(PAPER)
    axes.set_title(title, loc="left", color=INK, fontsize=12, fontweight="bold", pad=12)
    axes.set_xlabel(xlabel, color=MUTED)
    axes.set_ylabel(ylabel, color=MUTED)
    axes.tick_params(colors=MUTED, length=0)
    axes.spines[:].set_visible(False)
    axes.grid(color=RULE, linewidth=0.8)
    axes.set_axisbelow(True)
    return figure, axes


def _save(figure, path: Path) -> None:
    figure.savefig(path, dpi=150, facecolor=PAPER, metadata={"Software": None})
    plt.close(figure)


def save_all(folder: Path, y, p, scores: dict, fit: dict, importance: pd.Series, groups: dict):
    folder.mkdir(parents=True, exist_ok=True)

    figure, axes = _axes(
        f"ROC curve, area {scores['roc_auc']:.3f}",
        "Share of safe students flagged",
        "Share of at-risk students flagged",
    )
    wrong, hit, _ = roc_curve(y, p)
    axes.plot([0, 1], [0, 1], color=MUTED, linewidth=1, linestyle="--")
    axes.text(0.62, 0.55, "guessing", color=MUTED)
    axes.plot(wrong, hit, color=INK, linewidth=2)
    _save(figure, folder / "roc.png")

    figure, axes = _axes(
        f"Precision and recall, area {scores['pr_auc']:.3f}",
        "Recall: share of at-risk students flagged",
        "Precision: share of flags that are right",
    )
    precision, recall, _ = precision_recall_curve(y, p)
    base = fit["actual_rate"]
    axes.axhline(base, color=MUTED, linewidth=1, linestyle="--")
    axes.text(0.01, base - 0.045, f"flagging everyone: {base:.2f}", color=MUTED)
    axes.plot(recall[:-1], precision[:-1], color=INK, linewidth=2)
    axes.set_ylim(0, 1.02)
    _save(figure, folder / "precision_recall.png")

    figure, axes = _axes(
        f"Calibration, average gap {fit['expected_calibration_error']:.3f}",
        "Predicted risk (ten equal groups)",
        "Share who failed or withdrew",
    )
    bins = pd.DataFrame(fit["bins"])
    axes.plot([0, 1], [0, 1], color=MUTED, linewidth=1, linestyle="--")
    axes.text(0.7, 0.62, "perfect", color=MUTED)
    axes.plot(bins["predicted"], bins["actual"], color=INK, linewidth=2, marker="o", markersize=8)
    _save(figure, folder / "calibration.png")

    figure, axes = _axes(
        "What moves the score most", "Average size of effect (SHAP, log-odds)", "", (7, 5.4)
    )
    ordered = importance.sort_values()
    bars = axes.barh([LABELS[name] for name in ordered.index], ordered, color=INK, height=0.6)
    axes.bar_label(bars, fmt="%.2f", color=MUTED, padding=4, fontsize=8)
    axes.grid(axis="y", visible=False)
    _save(figure, folder / "shap_importance.png")

    rows = [
        (
            f"{column.replace('_', ' ')}: {name}" + (" *" if group["small_group"] else ""),
            group["recall"],
            group["false_positive_rate"],
        )
        for column in groups
        for name, group in groups[column].items()
    ][::-1]
    figure, axes = _axes(
        "Errors by group (never used as features)",
        "Share of students   (* = fewer than 100 students)",
        "",
        (7.5, 0.27 * len(rows) + 1.6),
    )
    names = [row[0] for row in rows]
    axes.scatter([r[1] for r in rows], names, color=BLUE, s=55, label="At-risk students flagged")
    axes.scatter(
        [r[2] for r in rows], names, color=BRICK, s=55, marker="D", label="Safe students flagged"
    )
    axes.set_xlim(0, 1)
    axes.margins(y=0.02)
    figure.legend(loc="outside lower center", ncols=2, frameon=False, labelcolor=INK)
    _save(figure, folder / "groups.png")
