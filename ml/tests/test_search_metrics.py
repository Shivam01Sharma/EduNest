"""Search scores and the decision rule, checked on small cases worked out by hand."""

import copy

import numpy as np
import pytest

from search import benchmark, config, metrics


def test_the_approved_benchmark_has_not_changed():
    assert {name: benchmark.sha256(name) for name in benchmark.PARTS} == config.BENCHMARK_SHA256


def test_rank_is_the_place_of_the_correct_notice():
    notices = np.array([[1.0, 0.0], [0.0, 1.0], [0.6, 0.8]])
    questions = np.array([[1.0, 0.0], [1.0, 0.0], [1.0, 0.0]])
    assert metrics.ranks(questions, notices, np.array([0, 1, 2])).tolist() == [1, 3, 2]


def test_a_tie_never_helps():
    same = np.ones((4, 1))
    assert metrics.ranks(np.ones((1, 1)), same, np.array([0])).tolist() == [4]


def test_scores():
    result = metrics.summary(np.array([1, 2, 10, 1]))
    assert result == pytest.approx({"recall@1": 0.5, "recall@5": 0.75, "mrr": 0.65})


def test_whole_topics_are_drawn():
    topics = np.array(["a", "a", "b", "c", "c", "c"])
    samples = metrics.topic_samples(topics, 200)
    assert (samples[:, 0] == samples[:, 1]).all() and (samples[:, 3] == samples[:, 5]).all()
    assert (samples[:, [0, 2, 3]].sum(axis=1) == 3).all()


def test_interval_is_around_the_difference():
    topics = np.repeat(np.arange(20), 5)
    old, new = np.full(100, 2), np.where(np.arange(100) % 4, 1, 3)
    line = metrics.compare(old, new, topics)["mrr"]
    low, high = line["difference_95"]
    assert low < line["difference"] < high
    assert line["difference"] == pytest.approx(line["fine_tuned"] - line["original"])


def _good() -> dict:
    line = {"original": 0.8, "fine_tuned": 0.9, "difference_95": [0.02, 0.2]}
    return {"mrr": dict(line), "recall@5": dict(line)}


@pytest.mark.parametrize(
    ("group", "metric", "change", "expected"),
    [
        (0, "mrr", {}, True),
        (0, "mrr", {"fine_tuned": 0.8}, False),
        (0, "mrr", {"difference_95": [0.0, 0.2]}, False),
        (1, "recall@5", {"fine_tuned": 0.8}, True),
        (1, "recall@5", {"fine_tuned": 0.79}, False),
        (2, "recall@5", {"fine_tuned": 0.79}, False),
    ],
)
def test_every_part_of_the_rule_is_needed(group, metric, change, expected):
    groups = [copy.deepcopy(_good()) for _ in range(3)]
    groups[group][metric].update(change)
    assert metrics.decide(*groups)["use_fine_tuned"] is expected
