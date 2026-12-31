import numpy as np
import pandas as pd
import pytest

from risk import config
from risk.features import FEATURES
from risk.metrics import at_threshold, bootstrap_ci, by_group, calibration, threshold_for_recall
from risk.models import make
from risk.train import choose_cutoff, choose_kind, dataset, folds


@pytest.fixture
def scored():
    rng = np.random.default_rng(1)
    p = rng.uniform(size=4000)
    return pd.DataFrame(
        {
            "id_student": rng.integers(0, 2500, 4000),
            "p": p,
            "y": (rng.uniform(size=4000) < p).astype(int),
            "gender": np.where(rng.uniform(size=4000) < 0.5, "F", "M"),
        }
    )


def test_no_student_is_in_both_training_and_validation(scored):
    seen = []
    for train, valid in folds(scored):
        students = scored["id_student"]
        assert not set(students.iloc[train]) & set(students.iloc[valid])
        seen += list(valid)
    assert sorted(seen) == list(range(len(scored)))


def test_target_and_unclear_withdrawals(tables):
    results = ["Pass", "Fail", "Withdrawn", "Withdrawn", "Withdrawn", "Distinction"]
    outcomes = tables.registrations[config.KEYS].assign(final_result=results)
    data, counts = dataset(tables, outcomes, 30)
    # Student 3 withdrew without a date; 4 had left; 6 had not joined.
    assert dict(zip(data["id_student"], data["y"], strict=True)) == {1: 0, 2: 1, 5: 1}
    assert counts["withdrawn_without_a_date"] == 1
    assert counts["left_or_not_joined_by_cutoff"] == 2


def test_selection_rules():
    assert choose_cutoff({30: 0.79, 60: 0.81, 90: 0.9}) == 60
    assert choose_cutoff({30: 0.7, 60: 0.72, 90: 0.75}) == 90
    assert choose_kind({"rule": 0.7, "logistic": 0.797, "xgboost": 0.8}) == "logistic"
    assert choose_kind({"rule": 0.7, "logistic": 0.79, "xgboost": 0.8}) == "xgboost"


def test_threshold_reaches_the_target_recall(scored):
    threshold = threshold_for_recall(scored["y"], scored["p"], 0.7)
    assert at_threshold(scored["y"], scored["p"], threshold)["recall"] >= 0.7
    assert at_threshold(scored["y"], scored["p"], threshold + 0.01)["recall"] < 0.7


def test_counts_at_a_threshold():
    line = at_threshold([1, 1, 0, 0, 0], [0.9, 0.2, 0.8, 0.1, 0.3], 0.5)
    assert (line["precision"], line["recall"], line["false_positive_rate"]) == (0.5, 0.5, 0.3333)


def test_calibration_and_interval_on_a_known_case(scored):
    good = calibration(scored["y"], scored["p"])
    assert good["expected_calibration_error"] < 0.03
    assert 0.9 < good["slope"] < 1.1
    assert calibration(scored["y"], scored["p"] ** 3)["expected_calibration_error"] > 0.1
    low, high = bootstrap_ci(scored["y"], scored["p"], scored["id_student"], 50)["roc_auc"]
    assert 0.8 < low < 0.833 < high < 0.86  # the true value is 5/6


def test_group_report_covers_everyone(scored):
    groups = by_group(scored, ["gender"], 0.5)["gender"]
    assert sum(group["n"] for group in groups.values()) == len(scored)


def test_rule_and_directions_of_the_model():
    rng = np.random.default_rng(2)
    x = pd.DataFrame(rng.uniform(0, 5, (600, len(FEATURES))), columns=list(FEATURES))
    y = rng.integers(0, 2, 600)  # pure noise: only the fixed directions give order
    model = make("xgboost", {"n_estimators": 20, "max_depth": 3}).fit(x, y)
    more_missing = model.predict_proba(x.assign(work_missing=x["work_missing"] + 3))[:, 1]
    assert (more_missing >= model.predict_proba(x)[:, 1] - 1e-6).all()
    signs = x.iloc[:1].assign(work_missing=1, work_late=0, days_inactive=20, score_mean=np.nan)
    assert make("rule", {}).predict_proba(signs)[0, 1] == 0.5
