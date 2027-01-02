"""The morning list: the right students, the right numbers, and nothing for parents."""

import datetime as dt

import pytest

from app.routers.early_bell import attendance_trend, marks_trend
from tests.conftest import B


@pytest.mark.parametrize("login", ["teacher1", "teacher2", "admin"])
def test_lists_exactly_the_flagged_students(client_for, login):
    client = client_for(login)
    bell = client.get("/api/early-bell").json()
    risk = [
        row
        for item in client.get("/api/classes").json()
        for row in client.get(f"/api/classes/{item['id']}/risk").json()
    ]
    assert bell["students_scored"] == len(risk)
    flagged = {row["student_id"]: row for row in risk if row["flagged"]}
    assert flagged
    assert {row["student_id"] for row in bell["students"]} == set(flagged)
    scores = [row["score"] for row in bell["students"]]
    assert scores == sorted(scores, reverse=True)
    for row in bell["students"]:
        assert row["reasons"] == flagged[row["student_id"]]["signals"]


def test_numbers_match_the_records(client_for, truth):
    bell = client_for("teacher1").get("/api/early-bell").json()
    last_day = dt.date.fromisoformat(bell["last_school_day"])
    monday = last_day - dt.timedelta(days=last_day.weekday())
    for row in bell["students"]:
        query = "SELECT day, status FROM attendance WHERE student_id = %s AND day >= %s"
        days = dict(truth.execute(query, (row["student_id"], monday)).fetchall())
        attended = sum(status != "absent" for status in days.values())
        assert len(row["attendance"]["points"]) == 6
        last_week = row["attendance"]["points"][-1]["percent"]
        assert last_week == pytest.approx(100 * attended / len(days), abs=0.06)
        assert row["absent_last_day"] == (days[last_day] == "absent")
        # Class teacher of 9-A: every subject. Only the teacher of English in 9-B.
        query = (
            "SELECT avg(100 * marks / max_marks) FROM exam_results r "
            "JOIN subjects s ON s.id = r.subject_id "
            "WHERE student_id = %s AND (%s OR s.code = 'ENG') "
            "GROUP BY exam_name ORDER BY min(exam_date)"
        )
        everything = row["class_name"] == "9-A"
        exams = [float(r[0]) for r in truth.execute(query, (row["student_id"], everything))]
        assert [p["percent"] for p in row["marks"]["points"]] == pytest.approx(exams, abs=0.06)


def test_last_day_is_the_last_marked_day(client_for, value, school_ids):
    day = value("SELECT max(day) FROM attendance WHERE school_id = %s", school_ids[B])
    for login in ("teacher1", "admin"):
        client = client_for(login, B)
        assert client.get("/api/attendance/last-day").json() == {"day": day.isoformat()}
        assert client.get("/api/early-bell").json()["last_school_day"] == day.isoformat()


def test_parents_are_refused(client_for):
    for client in (client_for("parent1"), client_for("parent2", B)):
        response = client.get("/api/early-bell")
        assert response.status_code == 403
        assert response.json() == {"detail": "Your role cannot do this"}


def test_schools_are_separate(client_for, column, school_ids):
    bell = client_for("admin", B).get("/api/early-bell").json()
    own = column("SELECT id FROM students WHERE school_id = %s", school_ids[B])
    assert {row["student_id"] for row in bell["students"]} <= set(own)


def test_direction_of_attendance():
    weeks = [dt.date(2026, 11, 16) + dt.timedelta(weeks=n) for n in range(4)]
    days = {week + dt.timedelta(days=n): week < weeks[2] or n > 1 for week in weeks for n in (0, 1)}
    found = attendance_trend(days, weeks)
    assert (found.direction, found.change) == ("falling", -100)
    assert [point.percent for point in found.points] == [100, 100, 0, 0]
    assert attendance_trend(dict.fromkeys(days, True), weeks).direction == "steady"
    empty = attendance_trend({}, weeks)
    assert empty.direction is None
    assert empty.points[0].percent is None


def test_direction_of_marks():
    assert marks_trend([("One", 50), ("Two", 56)]).direction == "rising"
    assert marks_trend([("One", 50), ("Two", 47)]).direction == "steady"
    assert marks_trend([("One", 50)]).direction is None
    assert marks_trend([]).direction is None
