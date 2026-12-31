"""The published search numbers follow from the saved places of all test questions."""

import json

import numpy as np

from search import benchmark, config, evaluate


def read(name: str) -> dict:
    return json.loads((config.RESULTS / name).read_text(encoding="utf-8"))


def test_scores_and_decision_follow_from_the_places():
    saved, part = read("embeddings.json"), benchmark.load("test")
    places = np.array([saved["places"][q.id] for q in part.questions])
    again = evaluate.report(part, places[:, 0], places[:, 1])
    for field in ("sizes", "scores", "questions_changed", "decision", "places"):
        assert saved[field] == json.loads(json.dumps(again[field]))


def test_the_tested_model_is_the_one_chosen_on_validation():
    chosen, tested = read("search_validation.json"), read("embeddings.json")
    assert tested["fine_tuned_sha256"] == chosen["model_sha256"]
    best = max(line["all"]["mrr"] for run in chosen["runs"] for line in run["epochs"])
    assert chosen["chosen"]["mrr"] == best


def test_the_limits_name_the_different_question_styles():
    limits = " ".join(read("embeddings.json")["limits"])
    assert "sentence patterns" in limits and "one by one" in limits and "same writer" in limits


def test_the_exported_file_is_close_to_pytorch():
    saved = read("search_export.json")
    line = saved["files"][saved["chosen"]]
    assert line["lowest_cosine"] >= saved["limits_set_before"]["cosine"]
    assert (saved["model"] == config.VERSION) is read("embeddings.json")["decision"][
        "use_fine_tuned"
    ]
