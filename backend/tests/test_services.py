"""The shared read functions protect themselves, because the assistant calls them without the
endpoints' role checks."""

import datetime as dt

import pytest
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app import services
from app.db import get_engine, set_school
from app.models import Role
from app.security import Identity
from tests.conftest import A, B

DAY = dt.date(2026, 12, 14)


@pytest.fixture
def ask_as(owner_engine, truth, school_ids):
    sessions = []

    def get(login: str) -> tuple[Session, Identity]:
        email = f"{login}@{A}.example"
        query = "SELECT id, role FROM users WHERE email = %s"
        user_id, role = truth.execute(query, (email,)).fetchone()
        db = Session(get_engine())
        sessions.append(db)
        set_school(db, school_ids[A])
        return db, Identity(user_id, school_ids[A], Role(role), login, email)

    yield get
    for db in sessions:
        db.close()


def status_of(call, *args) -> int:
    with pytest.raises(HTTPException) as error:
        call(*args)
    return error.value.status_code


def test_parents_get_no_risk_or_class_lists(ask_as, value):
    db, user = ask_as("parent1")
    child = value("SELECT student_id FROM parent_links WHERE parent_id = %s LIMIT 1", user.user_id)
    class_id = value("SELECT class_id FROM students WHERE id = %s", child)
    assert services.student_attendance(db, user, child).records
    assert status_of(services.student_risk, db, user, child) == 403
    assert status_of(services.class_risk, db, user, class_id) == 403
    assert status_of(services.class_attendance, db, user, class_id, DAY) == 403


@pytest.mark.parametrize("login", ["parent1", "teacher1", "admin"])
def test_other_schools_do_not_exist(ask_as, value, school_ids, login):
    db, user = ask_as(login)
    student = value("SELECT min(id) FROM students WHERE school_id = %s", school_ids[B])
    class_id = value("SELECT min(id) FROM classes WHERE school_id = %s", school_ids[B])
    assert status_of(services.student_attendance, db, user, student) == 404
    assert status_of(services.student_results, db, user, student) == 404
    assert status_of(services.class_timetable, db, user, class_id) == 404


def test_teachers_are_limited_to_their_classes(ask_as, value, school_ids):
    db, user = ask_as("teacher1")  # teaches grade 9 only
    find = "SELECT min(id) FROM classes WHERE school_id = %s AND grade = 10"
    class_id = value(find, school_ids[A])
    student = value("SELECT min(id) FROM students WHERE class_id = %s", class_id)
    assert status_of(services.student_risk, db, user, student) == 404
    assert status_of(services.class_risk, db, user, class_id) == 404
    assert status_of(services.class_attendance, db, user, class_id, DAY) == 404
