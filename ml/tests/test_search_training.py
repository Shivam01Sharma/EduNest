"""Training examples are built correctly and never touch the test part. No model is loaded."""

import ast
import inspect

import pytest

pytest.importorskip("torch", reason="needs uv sync --group search")

from search import benchmark, train
from search.encode import PASSAGE, QUERY


def test_each_example_has_its_notice_and_three_similar_ones():
    part = benchmark.load("train")
    rows = train.examples(part)
    notices = {n.id: n for n in part.notices}
    assert len(rows) == len(part.questions)
    for row, question in zip(rows, part.questions, strict=True):
        assert row["anchor"] == QUERY + question.text
        assert row["positive"] == PASSAGE + notices[question.notice].text
        wrong = {row[f"negative_{i}"].removeprefix(PASSAGE) for i in (1, 2, 3)}
        assert wrong == {
            n.text for n in part.notices if n.topic == question.topic and n.id != question.notice
        }


def test_training_never_loads_the_test_part():
    calls = [
        node.args[0].value
        for node in ast.walk(ast.parse(inspect.getsource(train)))
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "load"
    ]
    assert sorted(calls) == ["train", "validation"]
