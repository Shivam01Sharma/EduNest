"""The search benchmark is fair: complete, clear, and nothing is shared between its parts."""

from collections import Counter

import pytest

from search import benchmark

PARTS = {name: benchmark.load(name) for name in benchmark.PARTS}


def test_the_test_part_is_large_and_mostly_hinglish():
    questions = PARTS["test"].questions
    hinglish = sum(q.language == "hinglish" for q in questions) / len(questions)
    assert len(questions) >= 300
    assert 0.55 <= hinglish <= 0.65


@pytest.mark.parametrize("name", benchmark.PARTS)
def test_every_notice_is_whole_and_has_questions_in_both_languages(name):
    part = PARTS[name]
    asked = Counter((q.notice, q.language) for q in part.questions)
    for notice in part.notices:
        assert "{" not in notice.text and len(notice.body) <= benchmark.MAX_BODY
        assert asked[notice.id, "english"] and asked[notice.id, "hinglish"]


@pytest.mark.parametrize("name", benchmark.PARTS)
def test_no_question_or_notice_is_written_twice(name):
    part = PARTS[name]
    for texts in ([q.text for q in part.questions], [n.text for n in part.notices]):
        assert max(Counter(map(benchmark.normal, texts)).values()) == 1


@pytest.mark.parametrize("name", benchmark.PARTS)
def test_each_topic_has_similar_notices(name):
    assert set(Counter(n.topic for n in PARTS[name].notices).values()) == {4}


def test_no_topic_is_in_two_parts():
    topics = [topic.lower() for part in PARTS.values() for topic in part.topics]
    assert len(topics) == len(set(topics))


@pytest.mark.parametrize("name", list(benchmark.comparisons()))
def test_no_exact_or_near_duplicates_between_parts(name):
    first, second = benchmark.comparisons()[name]
    score, a, b = benchmark.closest(first, second, 1)[0]
    assert score < benchmark.NEAR_DUPLICATE, (a, b)


def test_the_duplicate_check_sees_copies_and_small_changes():
    known = ["Class 5 ka tetanus teeka kab lagega?", "When is the science fair?"]
    assert benchmark.closest(["when is the SCIENCE fair"], known, 1)[0][0] == 1
    changed = benchmark.closest(["Class 6 ka tetanus tika kab lagega?"], known, 1)[0]
    assert changed[0] >= benchmark.NEAR_DUPLICATE
