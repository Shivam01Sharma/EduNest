"""Read the raw OULAD files into small tables.

Outcomes and protected details are kept apart from the tables that features are built from,
so the feature code cannot use them by accident.
"""

from dataclasses import dataclass

import pandas as pd

from risk.config import COURSE, INTERIM, KEYS, PROTECTED, RAW, TEST_PRESENTATION


@dataclass(frozen=True)
class Tables:
    """Everything the feature code may see."""

    registrations: pd.DataFrame  # KEYS, date_registration, date_unregistration
    daily: pd.DataFrame  # KEYS, date, clicks: one row per student and active day
    work: pd.DataFrame  # COURSE, id_assessment, kind, due (exams are left out)
    submissions: pd.DataFrame  # id_assessment, id_student, submitted, banked, score


def read(name: str, **options) -> pd.DataFrame:
    path = RAW / name
    if not path.exists():
        raise SystemExit(f"{path} is missing. Run: python data/download_oulad.py")
    return pd.read_csv(path, na_values="?", **options)


def daily_clicks() -> pd.DataFrame:
    """10.6 million click rows added up per student and day, cached after the first run."""
    cache = INTERIM / "daily_clicks.parquet"
    if not cache.exists():
        clicks = read(
            "studentVle.csv",
            usecols=[*KEYS, "date", "sum_click"],
            dtype={
                "code_module": "category",
                "code_presentation": "category",
                "id_student": "int32",
                "date": "int16",
                "sum_click": "int32",
            },
        )
        daily = clicks.groupby([*KEYS, "date"], observed=True, as_index=False)["sum_click"].sum()
        cache.parent.mkdir(parents=True, exist_ok=True)
        daily.rename(columns={"sum_click": "clicks"}).to_parquet(cache, index=False)
    daily = pd.read_parquet(cache)
    return daily.astype({"code_module": str, "code_presentation": str, "id_student": "int64"})


def load(*, test: bool) -> tuple[Tables, pd.DataFrame]:
    """Tables and outcomes for the test presentation, or for all earlier ones."""

    def part(frame: pd.DataFrame) -> pd.DataFrame:
        is_test = frame["code_presentation"] == TEST_PRESENTATION
        return frame[is_test if test else ~is_test].reset_index(drop=True)

    assessments = part(read("assessments.csv"))
    work = assessments[assessments["assessment_type"] != "Exam"].rename(
        columns={"assessment_type": "kind", "date": "due"}
    )
    submissions = read("studentAssessment.csv").rename(
        columns={"date_submitted": "submitted", "is_banked": "banked"}
    )
    tables = Tables(
        registrations=part(read("studentRegistration.csv")),
        daily=part(daily_clicks()),
        work=work[[*COURSE, "id_assessment", "kind", "due"]].reset_index(drop=True),
        submissions=submissions[submissions["id_assessment"].isin(work["id_assessment"])],
    )
    outcomes = part(read("studentInfo.csv"))[[*KEYS, "final_result", *PROTECTED]]
    return tables, outcomes
