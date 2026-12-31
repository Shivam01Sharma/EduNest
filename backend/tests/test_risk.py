"""The risk endpoint: who may use it, what it says, and that parents get no hint."""

import re

import pytest

from app import risk
from tests.conftest import A

GOOD = {
    "clicks_total": 1500,
    "clicks_rank": 0.9,
    "clicks_before_start": 60,
    "clicks_last_14": 300,
    "clicks_change": 0.1,
    "active_days": 50,
    "active_days_last_14": 12,
    "days_inactive": 0,
    "work_due": 2,
    "work_missing": 0,
    "work_missing_share": 0,
    "work_late": 0,
    "days_early": 3,
    "scores_known": 2,
    "score_mean": 88,
    "score_last": 90,
}
BAD = GOOD | {
    "clicks_total": 40,
    "clicks_rank": 0.05,
    "clicks_last_14": 0,
    "clicks_change": -2,
    "active_days": 5,
    "active_days_last_14": 0,
    "days_inactive": 30,
    "work_missing": 1,
    "work_missing_share": 0.5,
    "scores_known": 1,
    "score_mean": 35,
    "score_last": 35,
}


@pytest.fixture(scope="module")
def classes(column, school_ids):
    """teacher1 teaches the first two classes only."""
    return column("SELECT id FROM classes WHERE school_id = %s ORDER BY id", school_ids[A])


def test_a_struggling_student_scores_higher_and_gets_reasons():
    good, bad = risk.assess([GOOD, BAD])
    assert good.score < 0.3 < 0.7 < bad.score
    assert (good.flagged, bad.flagged) == (False, True)
    assert 1 <= len(bad.signals) <= risk.MAX_SIGNALS


def test_sentences_are_true_and_not_repeated():
    effects = dict.fromkeys(GOOD, 0.1)
    assert risk.signals(GOOD, effects | {"score_mean": 0.0, "score_last": 0.0}) == []
    order = effects | {"work_missing": 0.9, "score_mean": 0.8, "score_last": 0.7}
    assert risk.signals(BAD, order | {"days_inactive": 0.6}) == [
        "1 piece of work not handed in, out of 2",
        "Average score so far is 35%",
        "No online activity for 30 days",
    ]
    assert risk.signals(BAD, dict.fromkeys(GOOD, -0.5)) == []


def test_unknown_scores_are_accepted_and_never_quoted():
    unknown = BAD | {"scores_known": 0, "score_mean": None, "score_last": None, "days_early": None}
    result = risk.assess([unknown])[0]
    assert result.flagged
    assert not any("score" in sentence for sentence in result.signals)


def test_no_records_means_no_answers():
    assert risk.assess([]) == []


def test_admin_sees_every_class(client_for, value, classes):
    seen = 0
    for class_id in classes:
        rows = client_for("admin").get(f"/api/classes/{class_id}/risk").json()
        assert len(rows) == value("SELECT count(*) FROM students WHERE class_id = %s", class_id)
        assert [row["score"] for row in rows] == sorted((r["score"] for r in rows), reverse=True)
        seen += sum(row["flagged"] for row in rows)
    assert 10 < seen < 60  # some students to look at, but not most of the school


def test_teacher_sees_only_own_classes(client_for, value, classes):
    teacher = client_for("teacher1")
    own = teacher.get(f"/api/classes/{classes[0]}/risk").json()
    assert teacher.get(f"/api/students/{own[0]['student_id']}/risk").json() == own[0]
    other = value("SELECT min(id) FROM students WHERE class_id = %s", classes[2])
    assert teacher.get(f"/api/classes/{classes[2]}/risk").status_code == 404
    assert teacher.get(f"/api/students/{other}/risk").status_code == 404


def test_answers_are_labelled_and_worded_with_care(client_for, classes):
    for row in client_for("admin").get(f"/api/classes/{classes[0]}/risk").json():
        assert row["is_demo"] is True
        assert "Not real students" in row["data_label"]
        assert "not causes" in row["note"]
        assert "Indian schools" in row["note"]
        assert not re.search(r"because|caused|will fail|nan|none", " ".join(row["signals"]).lower())


def test_parent_gets_no_score_and_no_hint(client_for, value, truth, school_ids):
    parent = client_for("parent1")
    child = parent.get("/api/students").json()[0]
    other = value(
        "SELECT max(id) FROM students WHERE school_id = %s AND id <> %s", school_ids[A], child["id"]
    )
    # The same answer for their child, another child and a child who does not exist.
    answers = {parent.get(f"/api/students/{i}/risk").text for i in (child["id"], other, 999999)}
    assert len(answers) == 1
    assert parent.get(f"/api/students/{child['id']}/risk").status_code == 403
    assert parent.get(f"/api/classes/{child['class_id']}/risk").status_code == 403
    for path in ("", "/attendance", "/results"):
        text = parent.get(f"/api/students/{child['id']}{path}").text.lower()
        assert "risk" not in text
        assert "flagged" not in text


def test_login_is_needed(owner_engine, classes):
    from fastapi.testclient import TestClient

    from app.main import app

    assert TestClient(app).get(f"/api/classes/{classes[0]}/risk").status_code == 401
