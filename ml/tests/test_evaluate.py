import json

import pytest

from risk import evaluate
from risk.features import FEATURES
from risk.plots import LABELS


def test_the_same_version_cannot_be_tested_twice(tmp_path, monkeypatch):
    result = tmp_path / "risk_model.json"
    monkeypatch.setattr(evaluate, "RESULT", result)
    evaluate.refuse_second_test("1.0.0")
    result.write_text(json.dumps({"model_version": "1.0.0"}))
    with pytest.raises(SystemExit, match="already tested"):
        evaluate.refuse_second_test("1.0.0")
    evaluate.refuse_second_test("1.1.0")


def test_every_feature_has_a_plain_name():
    assert set(LABELS) == set(FEATURES)
