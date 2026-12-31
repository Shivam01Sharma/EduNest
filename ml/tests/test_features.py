import math

import pandas as pd
import pytest

from risk import features
from risk.config import KEYS, PROTECTED
from risk.features import FEATURES, build
from risk.leakage import leaked_features


@pytest.fixture
def day30(tables):
    return build(tables, 30).set_index("id_student")


def test_only_students_enrolled_on_the_cutoff_day_are_included(tables):
    assert list(build(tables, 30)["id_student"]) == [1, 2, 3, 5]
    assert list(build(tables, 60)["id_student"]) == [1, 2, 3, 6]


def test_activity(day30):
    steady, fading, absent = day30.loc[1], day30.loc[2], day30.loc[3]
    assert (steady.clicks_total, steady.active_days, steady.days_inactive) == (180, 18, 1)
    assert (steady.clicks_before_start, steady.active_days_last_14) == (30, 7)
    assert (fading.clicks_total, fading.clicks_last_14, fading.days_inactive) == (60, 0, 19)
    assert fading.clicks_change < 0
    assert (absent.clicks_total, absent.active_days, absent.days_inactive) == (0, 0, 60)
    assert day30.clicks_rank.idxmax() == 1
    assert day30.clicks_rank.idxmin() == 3


def test_missing_and_late_work(day30):
    assert list(day30.work_due) == [3, 3, 3, 3]
    assert list(day30.work_missing) == [0, 2, 3, 2]
    assert list(day30.work_late) == [0, 1, 0, 0]
    assert day30.loc[2].days_early == -2
    assert day30.loc[3].work_missing_share == 1


def test_a_score_counts_only_after_it_could_have_been_marked(day30):
    # Work 103 was handed in on day 27 but would be marked on day 42, so its 10 is unknown.
    assert (day30.loc[1].scores_known, day30.loc[1].score_mean) == (2, 70)
    assert day30.loc[1].score_last == 60
    assert day30.loc[2].score_mean == 50  # due day 14, in on day 16, marked on day 30
    assert math.isnan(day30.loc[3].score_mean)
    assert day30.loc[5].score_mean == 70  # carried over from an earlier attempt


@pytest.mark.parametrize("cutoff", [15, 30, 60])
def test_nothing_after_the_cutoff_changes_a_feature(tables, cutoff):
    assert leaked_features(build, tables, cutoff) == []


@pytest.mark.parametrize("part", ["clicks", "submissions", "scores", "withdrawal"])
def test_the_leakage_check_catches_a_leak(tables, monkeypatch, part):
    """Break the feature code on purpose, one source at a time. The check must notice."""
    activity, coursework, enrolled = features.activity, features.coursework, features.enrolled
    if part == "clicks":
        monkeypatch.setattr(features, "activity", lambda daily, day: activity(daily, day + 1))
    elif part == "submissions":
        monkeypatch.setattr(features, "coursework", lambda t, s, day: coursework(t, s, day + 10))
    elif part == "scores":
        monkeypatch.setattr(features, "MARKING_DAYS", 0)
    else:

        def leaky(registrations, day):
            stays = registrations[registrations["date_unregistration"].isna()]
            return enrolled(stays, day)

        monkeypatch.setattr(features, "enrolled", leaky)
    assert leaked_features(build, tables, 30) != []


def test_protected_details_are_not_features(tables):
    names = set(build(tables, 30).columns)
    assert names == {*KEYS, *FEATURES}
    assert not names & {*PROTECTED, "final_result", "date_unregistration"}


def test_student_order_does_not_matter(tables):
    from dataclasses import replace

    mixed = replace(tables, daily=tables.daily.sample(frac=1, random_state=1))
    pd.testing.assert_frame_equal(build(tables, 30), build(mixed, 30))
