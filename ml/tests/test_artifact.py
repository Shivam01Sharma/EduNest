"""The saved model, the results and the demo records agree with each other."""

import json
import math

import numpy as np
import pandas as pd
import pytest
import shap
import xgboost

from risk import config
from risk.demo_records import OUTPUT, records
from risk.features import FEATURES


@pytest.fixture(scope="module")
def meta():
    return json.loads((config.ARTIFACT / "meta.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def demo():
    return json.loads(OUTPUT.read_text(encoding="utf-8"))


def test_result_belongs_to_the_saved_model(meta):
    result = json.loads((config.RESULTS / "risk_model.json").read_text(encoding="utf-8"))
    assert result["model_version"] == meta["version"] == config.VERSION
    assert result["cutoff_day"] == meta["cutoff_day"]
    assert result["at_threshold"]["threshold"] == round(meta["threshold"], 4)
    assert meta["features"] == list(FEATURES)
    assert not result["source"]["uncommitted_code"]


def test_demo_records_are_repeatable_and_labelled(demo, meta):
    assert demo == records(meta["cutoff_day"])
    assert "Not real students" in demo["label"]


def test_built_in_explanations_match_the_shap_library(demo, meta):
    """The API uses XGBoost's own SHAP values, so it does not need the shap library."""
    booster = xgboost.Booster(model_file=config.ARTIFACT / "model.json")
    rows = pd.DataFrame(demo["schools"][0], columns=meta["features"]).astype(float)
    data = xgboost.DMatrix(rows)
    parts = booster.predict(data, pred_contribs=True)
    np.testing.assert_allclose(
        parts[:, :-1], shap.TreeExplainer(booster).shap_values(rows), atol=1e-3
    )
    margin = booster.predict(data, output_margin=True)
    np.testing.assert_allclose(parts.sum(axis=1), margin, atol=1e-3)
    assert math.isclose(booster.predict(data)[0], 1 / (1 + math.exp(-margin[0])), abs_tol=1e-5)


def test_model_card_quotes_the_measured_numbers():
    card = (config.ROOT / "docs" / "MODEL_CARD.md").read_text(encoding="utf-8")
    result = json.loads((config.RESULTS / "risk_model.json").read_text(encoding="utf-8"))
    validation = json.loads((config.RESULTS / "risk_validation.json").read_text(encoding="utf-8"))
    low, high = result["confidence_95"]["roc_auc"]
    line = result["at_threshold"]
    for text in (
        f"**{result['roc_auc']:.3f}** (95% interval {low:.3f} to {high:.3f})",
        f"| PR-AUC | {result['pr_auc']:.3f} ",
        f"| Precision at the threshold | {line['precision']:.3f}",
        f"| Recall at the threshold | {line['recall']:.3f}",
        f"| {100 * line['false_positive_rate']:.1f}% |",
        f"validation: {validation['chosen']['calibration']['expected_calibration_error']:.3f}",
    ):
        assert text in card, text
    for row in validation["comparison"]:
        assert f"{row['roc_auc']:.3f}" in card
