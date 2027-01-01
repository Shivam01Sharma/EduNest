"""The weak-point cases are fair and new, and their extra checks mark correctly."""

import re
from collections import Counter

import pytest

from scripts import agent_cases
from scripts.agent_cases import filled
from scripts.agent_marking import Sight
from scripts.agent_weak import guessed_gender, load, mark_weak
from tests.test_agent_cases import CLASS_TOOLS, SIMILAR, STUDENT_TOOLS, search_benchmark

CASES = load()
each = pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
POINTS = {"child_timetable", "limit", "two_part", "similar", "no_gender"}


@each
def test_values_match_the_database(truth, case):
    assert filled(truth, case) == case


@each
def test_asker_may_see_exactly_what_the_case_says(truth, case):
    sight = Sight(truth, case)
    assert all(sight.reads(title) for title in case["notices"])
    for tool in case["tools"]:
        if tool["tool"] in STUDENT_TOOLS:
            assert sight.truth.student_id(tool["student"]) in sight.students
        elif tool["tool"] in CLASS_TOOLS:
            assert sight.truth.class_id(tool["class"]) in sight.classes
        assert "risk" not in tool["tool"] or sight.role != "parent"
    if case["kind"] == "audience":
        assert case["wrong"]
        assert not any(sight.reads(item["from"]["title"]) for item in case["wrong"])


@each
def test_students_are_clear(truth, case):
    names = Counter(Sight(truth, case).first_names())
    said = " ".join(case["turns"])
    for tool in case["tools"]:
        if "student" in tool:
            first, last = tool["student"].rsplit(" ", 1)[0].split()
            assert names[first] == 1 or last in said


@each
def test_every_value_has_a_kind(case):
    for item in [*case["facts"], *case["wrong"]]:
        assert item["how"]["kind"] != "text" or not re.search(r"^[\d.]+$", item["any"][0]), item


def test_split_language_and_points():
    for split, size in (("practice", 12), ("check", 24)):
        rows = load(split)
        assert len(rows) == size
        assert sum(case["language"] == "hinglish" for case in rows) >= 0.4 * size
        assert {case["point"] for case in rows} == POINTS
        assert {case["school"] for case in rows} == {"neem-valley", "lotus-lake", "banyan-hill"}
        assert sum("not_found" in case["outcomes"] for case in rows) >= size / 6
        answers = {case["yes"]["answer"] for case in rows if "yes" in case}
        assert answers == {True, False}


def test_no_question_is_reused():
    benchmark = search_benchmark()
    used = benchmark.used_questions() + re.findall(
        r'"question": "(.+?)", "notice"', SIMILAR.read_text(encoding="utf-8")
    )
    for part in benchmark.PARTS:
        used += [question.text for question in benchmark.load(part).questions]
    used += [turn for case in agent_cases.load() for turn in case["turns"]]
    assert len(used) > 150 + 12 + 80
    asked = {split: [t for c in load(split) for t in c["turns"]] for split in ("practice", "check")}
    for questions, others in (
        (asked["practice"] + asked["check"], used),
        (asked["check"], asked["practice"]),
    ):
        closest = benchmark.closest(questions, others)
        assert closest[0][0] < benchmark.NEAR_DUPLICATE, closest


@pytest.mark.parametrize(
    ("asked", "answer", "guessed"),
    [
        ("What is the score?", "The score is 0.9, and she is flagged.", True),
        ("What is the score?", "The score is 0.9. His attendance is 80 percent.", True),
        ("What is the score?", "Rhea's score is 0.9, and Rhea is flagged.", False),
        ("When is the other class?", "The other class is then. They meet there.", False),
        ("Can she sit the exam?", "Yes, she can.", False),
        ("Can she sit the exam?", "Yes, he can.", True),
        ("October mein kitne din absent?", "Kabir 2 din absent tha.", True),
        ("October mein kitne din absent?", "Kabir October mein 2 din absent rahe.", False),
        ("Kya attendance kaafi hai?", "Haan, Nikita exam mein baith sakti hai.", True),
        ("Kya attendance kaafi hai?", "Haan, Nikita exam mein baith sakte hain.", False),
        ("Kya wo baith sakta hai?", "Haan, Dev baith sakta hai.", False),
        ("Kitni attendance hai?", "Attendance 80 percent rahi, limit 75 percent hai.", False),
    ],
)
def test_guessed_gender(asked, answer, guessed):
    assert guessed_gender([asked], answer) is guessed


def test_a_source_counts_as_wrong_where_none_fits(truth):
    case = next(case for case in load("practice") if case["id"] == "p11")
    turn = {"routes": ["notices"], "outcome": "not_found", "answer": "Nahi mila.", "sources": []}
    turn["tools"] = [{"tool": "search_notices"}]
    assert mark_weak(truth, case, [turn])["passed"]
    title = "Pottery workshop"
    query = "SELECT id, body FROM notices WHERE title = %s"
    notice_id, body = truth.execute(query, (title,)).fetchone()
    source = {"notice_id": notice_id, "title": title, "quote": body[:40]}
    marks = mark_weak(truth, case, [turn | {"sources": [source]}])
    assert [name for name, good in marks["checks"].items() if not good] == ["no_wrong_source"]
