"""Check that features do not depend on anything that happened after the cutoff day."""

from collections.abc import Callable
from dataclasses import replace

import numpy as np
import pandas as pd

from risk.config import MARKING_DAYS
from risk.data import Tables


def change_future(tables: Tables, cutoff: int) -> Tables:
    """A copy in which everything not yet known on the cutoff day is different."""
    registrations = tables.registrations.copy()
    later = registrations["date_unregistration"] > cutoff
    unknown = later | registrations["date_unregistration"].isna()
    registrations.loc[unknown, "date_unregistration"] = np.where(later[unknown], np.nan, cutoff + 1)

    daily = tables.daily.copy()
    daily.loc[daily["date"] > cutoff, "clicks"] = 9999
    extra = tables.daily.drop_duplicates(["code_module", "code_presentation", "id_student"])
    daily = pd.concat([daily, extra.assign(date=cutoff + 1, clicks=9999)], ignore_index=True)

    submissions = tables.submissions.merge(
        tables.work[["id_assessment", "kind", "due"]], on="id_assessment"
    )
    known_on = submissions[["due", "submitted"]].max(axis=1)
    known_on += np.where(submissions["kind"] == "TMA", MARKING_DAYS, 0)
    unmarked = (known_on > cutoff) & (submissions["banked"] != 1)
    submissions.loc[unmarked, "score"] = 100 - submissions.loc[unmarked, "score"].fillna(0)
    submissions.loc[submissions["submitted"] > cutoff, "submitted"] += 50
    return replace(
        tables,
        registrations=registrations,
        daily=daily,
        submissions=submissions[tables.submissions.columns],
    )


def leaked_features(
    build: Callable[[Tables, int], pd.DataFrame], tables: Tables, cutoff: int
) -> list[str]:
    """Names of features that move when only the future changes. Empty means no leak."""
    now, other = build(tables, cutoff), build(change_future(tables, cutoff), cutoff)
    if len(now) != len(other):
        return ["who is included"]
    return [name for name in now if not now[name].equals(other[name])]
