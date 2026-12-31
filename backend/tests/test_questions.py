"""The evaluation questions agree with the demo notices, and the scoring code works.

No AI is called here.
"""

import json
from collections import Counter
from types import SimpleNamespace

import pytest
from langchain_core.runnables import RunnableLambda
from sqlalchemy.orm import Session

from app import scope
from app.db import get_engine
from app.rag.answer import Draft
from app.rag.answer import Quote as Q
from scripts import evaluate_rag as ev
from scripts.testdb import WordEmbeddings

QUESTIONS = ev.load_questions("dev") + ev.load_questions("test")


def test_the_set_is_complete_and_split_before_tuning():
    assert Counter(q["split"] for q in QUESTIONS) == {"dev": 50, "test": 100}
    assert len({q["id"] for q in QUESTIONS}) == 150
    asked = Counter((q["school"], q["asker"], q["question"].lower()) for q in QUESTIONS)
    assert max(asked.values()) == 1
    for kind, total in Counter(q["kind"] for q in QUESTIONS).items():
        assert sum(q["kind"] == kind and q["split"] == "dev" for q in QUESTIONS) == total // 3
    assert Counter(q["language"] for q in QUESTIONS)["hinglish"] >= 50


@pytest.mark.parametrize("question", QUESTIONS, ids=lambda q: q["id"])
def test_expected_answer_is_in_a_current_notice_this_person_may_read(owner_engine, question):
    if not question["answerable"]:
        assert not question["notices"] and not question["facts"] and question["answer"] is None
        return
    with Session(get_engine()) as db:
        user = ev.identity(db, question)
        readable = {n.title: n.body for n in db.scalars(scope.current_notices(user))}
    assert question["notices"] and set(question["notices"]) <= set(readable)
    source = " ".join(readable[title] for title in question["notices"])
    for options in question["facts"]:
        assert any(ev.says(source, option) for option in options), options
    assert question["facts"]
    assert ev.verdict(question, True, question["answer"])  # the scoring accepts our own answer
    for options in question["facts"]:
        assert any(ev.says(question["answer"], option) for option in options), options


@pytest.mark.parametrize(
    ("text", "fact", "expected"),
    [
        ("Pay by January 10th, 2027.", "10 january", True),
        ("Pay by 10th January.", "10 january", True),
        ("It costs Rs 4200.", "4,200", True),
        ("It costs Rs 14,200.", "4,200", False),
        ("On 18 January", "8 january", False),
        ("Chapters 10 to 12", "1", False),
    ],
)
def test_fact_matching(text, fact, expected):
    assert ev.says(text, fact) is expected


def test_provider_errors_wait_then_stop_without_a_result():
    waits, calls = [], []

    def busy():
        calls.append(1)
        raise RuntimeError("503 UNAVAILABLE")

    assert ev.patient(busy, waits.append) is None
    assert waits == list(ev.WAITS) and len(calls) == len(ev.WAITS) + 1

    def asks_for_time():
        raise RuntimeError("429 RESOURCE_EXHAUSTED retryDelay': '75s'")

    waits.clear()
    ev.patient(asks_for_time, waits.append)
    assert waits[0] == 76

    def used_up():
        raise RuntimeError("429 quotaId: GenerateRequestsPerDayPerProjectPerModel-FreeTier")

    with pytest.raises(ev.DailyLimit):
        ev.patient(used_up, waits.append)
    with pytest.raises(KeyError):  # our own bugs are not provider errors
        ev.patient(lambda: {}["x"], waits.append)


@pytest.fixture
def small_run(owner_engine, monkeypatch, tmp_path):
    monkeypatch.setattr(ev, "PROGRESS", tmp_path)
    monkeypatch.setattr(ev, "TEST_RUN", tmp_path / "test_run.json")
    monkeypatch.setattr(ev, "get_embedder", WordEmbeddings)
    monkeypatch.setattr(ev, "WAITS", ())
    chosen = [q for q in QUESTIONS if q["kind"] in ("outdated", "other_school")][:30]
    monkeypatch.setattr(ev, "load_questions", lambda split: chosen)
    return chosen


def test_a_stopped_run_continues_and_scores_add_up(small_run, capsys):
    calls = []

    def writer(value):
        calls.append(1)
        if len(calls) == 11:
            raise RuntimeError("429 PerDay")
        text = value.to_string()
        first = json.loads(text[text.index("[") : text.rindex("]") + 1])[0]
        sentence = first["text"].split(". ")[0]
        quote = Q(number=1, sentence=sentence)
        return Draft(language="english", found=True, answer=sentence, quotes=[quote])

    with pytest.raises(SystemExit, match="Daily limit"):
        ev.answers("dev", "hybrid", RunnableLambda(writer))
    saved = len(ev.read(ev.progress("answers", "dev", "hybrid")))
    assert 10 <= saved < 30
    assert f"{saved} of 30" in capsys.readouterr().out
    before = len(calls)
    ev.answers("dev", "hybrid", RunnableLambda(writer))
    assert len(calls) - before == 30 - saved  # finished questions are not asked again

    async def value():
        return SimpleNamespace(value=0.5)

    ev.judge("dev", "hybrid", lambda question, row: {"faithfulness": value})
    scores = ev.answer_scores("dev", "hybrid")
    assert scores["questions"] == scores["correct"]["of"] == 30
    assert scores["correct"]["passed"] + len(scores["failures"]) == 30
    assert scores["notices_from_another_school"] == 0
    assert scores["ragas"]["faithfulness"]["mean"] == 0.5
    json.dumps(scores, allow_nan=False)


def test_judge_check_and_sample(small_run, monkeypatch, tmp_path):
    rows = [{"id": q["id"], "correct": True, "answer": "It is 5."} for q in small_run[:12]]
    for row in rows:
        ev.save(ev.progress("answers", "dev", "hybrid"), row)
    plan = [{"id": row["id"], "right": "5", "wrong": "6"} for row in rows]
    for name in ("JUDGE_PAIRS", "JUDGE_CHECK", "SAMPLE"):
        monkeypatch.setattr(ev, name, tmp_path / name)
    ev.JUDGE_PAIRS.write_text(json.dumps(plan), encoding="utf-8")

    def judge(blind):
        def score(question, row):
            async def value():
                return SimpleNamespace(value=1.0 if "5" in row["answer"] or blind else 0.0)

            return {"faithfulness": value}

        return score

    for blind in (True, False):
        ev.check_judge("hybrid", judge(blind))
        result = json.loads(ev.JUDGE_CHECK.read_text(encoding="utf-8"))
        assert result["passed"] is not blind and result["clearly_lower"] == (0 if blind else 12)

    monkeypatch.setattr(ev, "SAMPLE_SIZE", 10)
    ev.sample()
    chosen = json.loads(ev.SAMPLE.read_text(encoding="utf-8"))["ids"]
    assert len(set(chosen)) == 10
    assert sorted(q["id"] for q in ev.to_judge("test", small_run, {})) == chosen
    with pytest.raises(SystemExit, match="already"):
        ev.sample()


def test_test_questions_refuse_a_changed_setup(small_run, monkeypatch):
    monkeypatch.setattr(ev, "git", lambda *args: "")
    ev.allow_test("hybrid")
    ev.allow_test("hybrid")
    with pytest.raises(SystemExit, match="another setup"):
        ev.allow_test("meaning")


def test_test_questions_need_committed_code(small_run, monkeypatch):
    monkeypatch.setattr(ev, "git", lambda *args: " M backend/app/rag/search.py")
    with pytest.raises(SystemExit, match="Commit"):
        ev.allow_test("hybrid")
