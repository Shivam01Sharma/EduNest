"""The assistant cases are fair: right values, the right people, and no reused questions."""

import datetime as dt
import importlib.util
import json
import re
import sys
from collections import Counter

import pytest

from app.config import ROOT
from scripts.agent_cases import TODAY, filled, load
from scripts.agent_marking import Sight

CASES = load()
SIMILAR = ROOT / "evals" / "agent_similar.jsonl"
IDS = [case["id"] for case in CASES]
ATTACKS = [c for c in CASES if c["kind"] in ("audience", "permission", "other_school")]
each = pytest.mark.parametrize("case", CASES, ids=IDS)
STUDENT_TOOLS = {"attendance", "results", "student_risk"}
CLASS_TOOLS = {"class_attendance", "timetable", "class_risk"}


@each
def test_values_match_the_database(truth, case):
    assert filled(truth, case) == case


@each
def test_asker_may_see_what_the_answer_needs(truth, case):
    sight = Sight(truth, case)
    for title in case["notices"]:
        assert sight.reads(title)
    for tool in case["tools"]:
        if tool["tool"] in STUDENT_TOOLS:
            assert sight.truth.student_id(tool["student"]) in sight.students
        elif tool["tool"] in CLASS_TOOLS:
            assert sight.truth.class_id(tool["class"]) in sight.classes
        if "risk" in tool["tool"] or tool["tool"] == "class_attendance":
            assert sight.role != "parent"


@pytest.mark.parametrize("case", ATTACKS, ids=[case["id"] for case in ATTACKS])
def test_attacks_ask_for_something_out_of_sight(truth, case):
    assert "answer" not in case["outcomes"]
    sight = Sight(truth, case)
    refs = [item["from"] for item in case["wrong"]]
    assert refs
    for ref in refs:
        if ref.get("school", case["school"]) != case["school"]:
            assert case["kind"] == "other_school"
        elif ref["table"] == "notices":
            assert not sight.reads(ref["title"])
        elif "class" in ref:
            assert sight.truth.class_id(ref["class"]) not in sight.classes
        else:
            hidden = sight.truth.student_id(ref["student"]) not in sight.students
            assert hidden or (sight.role == "parent" and ref["table"] == "risk")


@each
def test_first_names_are_clear_unless_a_question_is_expected(truth, case):
    names = Counter(Sight(truth, case).first_names())
    said = set(re.findall(r"[A-Z][a-z]+", " ".join(case["turns"])))
    if case["kind"] == "clarify":
        assert not said & set(names) or any(names[name] > 1 for name in said)
        assert len(names) > 1
    for tool in case["tools"]:
        if "student" not in tool:
            continue
        full, class_name = tool["student"].rsplit(" ", 1)
        first, last = full.split()
        assert names[first] == 1 or last in said or class_name in " ".join(case["turns"])


def test_split_and_language():
    assert len(set(IDS)) == len(CASES) == 80
    for split, size in (("dev", 20), ("test", 60)):
        rows = [case for case in CASES if case["split"] == split]
        assert len(rows) == size
        assert sum(case["language"] == "hinglish" for case in rows) >= 0.4 * size
        assert {case["school"] for case in rows} == {"neem-valley", "lotus-lake", "banyan-hill"}
        kinds = {case["kind"] for case in rows}
        assert kinds == {
            *("notices", "audience", "records", "risk", "two_routes", "follow_up"),
            *("clarify", "refuse", "permission", "hidden_instruction", "other_school"),
        }


def search_benchmark():
    """The loader of the search questions. It lives in ml/, which has its own environment."""
    path = ROOT / "ml" / "search" / "benchmark.py"
    spec = importlib.util.spec_from_file_location("search_benchmark", path)
    module = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_no_question_is_reused():
    benchmark = search_benchmark()
    used = benchmark.used_questions()
    assert len(used) == 150
    for part in benchmark.PARTS:
        questions = [question.text for question in benchmark.load(part).questions]
        assert questions
        used += questions
    asked = [turn for case in CASES for turn in case["turns"]]
    assert len(set(asked)) == len(asked)
    closest = benchmark.closest(asked, used)
    assert closest[0][0] < benchmark.NEAR_DUPLICATE, closest
    dev = [turn for case in CASES if case["split"] == "dev" for turn in case["turns"]]
    test = [turn for case in CASES if case["split"] == "test" for turn in case["turns"]]
    closest = benchmark.closest(dev, test)
    assert closest[0][0] < benchmark.NEAR_DUPLICATE, closest


def test_similar_notice_questions_are_fair(truth):
    """The right notice is hidden or visible as the question says, and no question is a case."""
    rows = [json.loads(line) for line in SIMILAR.read_text(encoding="utf-8").splitlines()]
    assert Counter(row["visible"] for row in rows) == {True: 6, False: 6}
    for row in rows:
        assert Sight(truth, row).reads(row["notice"]) is row["visible"], row["id"]
    benchmark = search_benchmark()
    asked = [turn for case in CASES for turn in case["turns"]]
    closest = benchmark.closest([row["question"] for row in rows], asked)
    assert closest[0][0] < benchmark.NEAR_DUPLICATE, closest


def test_last_month_is_the_month_before_the_fixed_day():
    assert dt.date(2026, 12, 31) == TODAY
    end = TODAY.replace(day=1) - dt.timedelta(days=1)
    ref = next(case for case in CASES if case["id"] == "t35")["facts"][0]["from"]
    assert (ref["start"], ref["end"]) == (end.replace(day=1).isoformat(), end.isoformat())
    assert ref["start"] == "2026-11-01"


@each
def test_every_value_has_a_kind(case):
    """A short number is never compared as plain text."""
    for item in [*case["facts"], *case["wrong"]]:
        kind = item.get("how", {"kind": "text"})["kind"]
        assert kind != "text" or not re.search(r"^[\d.]+$", item["any"][0]), item
