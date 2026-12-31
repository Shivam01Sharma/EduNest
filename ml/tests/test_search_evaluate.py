"""The final comparison runs once and reports what the ranks say. No model is loaded."""

import json

import numpy as np
import pytest

from search import benchmark, config, evaluate


def test_a_second_test_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(evaluate, "RESULT", tmp_path / "embeddings.json")
    evaluate.refuse_second_test()
    evaluate.RESULT.write_text(json.dumps({"model_version": config.VERSION}), encoding="utf-8")
    with pytest.raises(SystemExit, match="already tested"):
        evaluate.refuse_second_test()


def test_report_follows_the_ranks():
    part = benchmark.load("validation")
    worse, better = np.full(len(part.questions), 7), np.ones(len(part.questions), dtype=int)
    won = evaluate.report(part, worse, better)
    assert won["decision"]["use_fine_tuned"]
    assert won["scores"]["all"]["mrr"]["fine_tuned"] == 1
    assert won["questions_changed"]["correct_notice_higher"] == len(part.questions)
    assert not evaluate.report(part, better, worse)["decision"]["use_fine_tuned"]
    assert not evaluate.report(part, better, better)["decision"]["use_fine_tuned"]
