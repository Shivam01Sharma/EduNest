"""Features for one student in one course, using only what was known on the cutoff day."""

import numpy as np
import pandas as pd

from risk.config import COURSE, KEYS, MARKING_DAYS
from risk.data import Tables

# Name: direction the model must respect. 1 = more means more risk, -1 = less risk, 0 = free.
# Fixed directions stop odd explanations such as "a high score raises the risk".
FEATURES = {
    "clicks_total": -1,
    "clicks_rank": -1,
    "clicks_before_start": 0,
    "clicks_last_14": -1,
    "clicks_change": 0,
    "active_days": -1,
    "active_days_last_14": -1,
    "days_inactive": 1,
    "work_due": 0,
    "work_missing": 1,
    "work_missing_share": 1,
    "work_late": 1,
    "days_early": 0,
    "scores_known": 0,
    "score_mean": -1,
    "score_last": -1,
}
NEVER_ACTIVE_EXTRA = 30  # days_inactive for someone who never opened the course site


def enrolled(registrations: pd.DataFrame, cutoff: int) -> pd.DataFrame:
    """Students who had joined and had not left by the cutoff day."""
    joined = ~(registrations["date_registration"] > cutoff)
    left = registrations["date_unregistration"] <= cutoff
    return registrations.loc[joined & ~left, KEYS].reset_index(drop=True)


def activity(daily: pd.DataFrame, cutoff: int) -> pd.DataFrame:
    seen = daily[daily["date"] <= cutoff]
    recent = seen["date"] > cutoff - 14
    before = (seen["date"] > cutoff - 28) & ~recent
    parts = seen[KEYS].assign(
        clicks_total=seen["clicks"],
        clicks_before_start=seen["clicks"].where(seen["date"] < 0, 0),
        clicks_last_14=seen["clicks"].where(recent, 0),
        clicks_prior_14=seen["clicks"].where(before, 0),
        active_days=1,
        active_days_last_14=recent.astype(int),
    )
    table = parts.groupby(KEYS).sum()
    table["days_inactive"] = cutoff - seen.groupby(KEYS)["date"].max()
    return table


def coursework(tables: Tables, students: pd.DataFrame, cutoff: int) -> pd.DataFrame:
    handed_in = tables.submissions[tables.submissions["submitted"] <= cutoff]
    pairs = students.merge(tables.work, on=COURSE).merge(
        handed_in, on=["id_assessment", "id_student"], how="left"
    )
    is_due = pairs["due"] <= cutoff
    is_in = pairs["submitted"].notna()
    banked = pairs["banked"] == 1  # carried over from an earlier attempt, so known from day 0
    marked_on = pairs[["due", "submitted"]].max(axis=1) + np.where(
        pairs["kind"] == "TMA", MARKING_DAYS, 0
    )
    score = pairs["score"].where(is_in & (banked | (marked_on <= cutoff)))
    parts = pairs[KEYS].assign(
        work_due=is_due.astype(int),
        work_missing=(is_due & ~is_in).astype(int),
        work_late=(is_due & is_in & ~banked & (pairs["submitted"] > pairs["due"])).astype(int),
        scores_known=score.notna().astype(int),
    )
    table = parts.groupby(KEYS).sum()
    early = (pairs["due"] - pairs["submitted"]).where(is_in & ~banked)
    table["days_early"] = early.groupby([pairs[k] for k in KEYS]).mean()
    table["score_mean"] = score.groupby([pairs[k] for k in KEYS]).mean()
    latest = pairs.assign(score=score).dropna(subset=["score"])
    latest = latest.sort_values(["due", "id_assessment"], kind="stable")
    table["score_last"] = latest.groupby(KEYS)["score"].last()
    return table


def build(tables: Tables, cutoff: int) -> pd.DataFrame:
    """One row per student still enrolled on the cutoff day: KEYS and then FEATURES."""
    students = enrolled(tables.registrations, cutoff)
    rows = students.join(activity(tables.daily, cutoff), on=KEYS)
    counts = [name for name in rows.columns if name not in (*KEYS, "days_inactive")]
    rows[counts] = rows[counts].fillna(0)
    rows["days_inactive"] = rows["days_inactive"].fillna(cutoff + NEVER_ACTIVE_EXTRA)
    rows["clicks_change"] = np.log1p(rows["clicks_last_14"]) - np.log1p(rows["clicks_prior_14"])
    rows["clicks_rank"] = rows.groupby(COURSE)["clicks_total"].rank(pct=True)
    rows = rows.join(coursework(tables, students, cutoff), on=KEYS)
    counts = ["work_due", "work_missing", "work_late", "scores_known"]
    rows[counts] = rows[counts].fillna(0)
    rows["work_missing_share"] = rows["work_missing"] / rows["work_due"].where(rows["work_due"] > 0)
    rows[list(FEATURES)] = rows[list(FEATURES)].astype(float)
    return rows[[*KEYS, *FEATURES]]
