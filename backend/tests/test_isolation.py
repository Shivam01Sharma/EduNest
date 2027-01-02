"""Proof that one school cannot read or write another school's data.

Queries here leave out the school filter on purpose: PostgreSQL itself must stop them.
Table lists come from the models, so a new table is checked automatically.
"""

import pytest
from psycopg.errors import ForeignKeyViolation, InsufficientPrivilege
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError, ProgrammingError
from sqlalchemy.orm import Session

from app import scope
from app.db import get_engine, lookup, set_school
from app.models import Base, SchoolClass, Student, User
from tests.conftest import A, B

OWNED = sorted(set(Base.metadata.tables) - {"schools"})
WRITABLE = ["attendance", "exam_results", "notices", "timetable_slots"]


@pytest.fixture(scope="module", autouse=True)
def rows_exist(client_for, truth, school_ids):
    """Log in and chat at both schools, so that these tables have rows to protect too."""
    for school in (A, B):
        client_for("admin", school)
        truth.execute(
            """WITH chat AS (
                 INSERT INTO chats (school_id, user_id)
                 SELECT school_id, id FROM users WHERE email = %s RETURNING school_id, id)
               INSERT INTO chat_messages (school_id, chat_id, question, understood, outcome, answer)
               SELECT school_id, id, 'Q', '{}', 'answer', 'A' FROM chat""",
            (f"admin@{school}.example",),
        )
        for query in (
            """INSERT INTO changes (school_id, user_id, kind, what)
               SELECT school_id, id, 'people', 'W' FROM users WHERE school_id = %(s)s LIMIT 1""",
            "INSERT INTO school_logos (school_id, png) VALUES (%(s)s, 'x')",
            """INSERT INTO substitutions
                 (school_id, day, period, class_id, subject_id, absent_id, substitute_id)
               SELECT school_id, '2026-12-14', period, class_id, subject_id, teacher_id,
                      (SELECT min(id) FROM users WHERE school_id = %(s)s)
               FROM timetable_slots WHERE school_id = %(s)s LIMIT 1""",
        ):
            truth.execute(query, {"s": school_ids[school]})


@pytest.fixture
def app_db(owner_engine, school_ids):
    """The API's own database role, inside school A."""
    with Session(get_engine()) as db:
        set_school(db, school_ids[A])
        yield db
        db.rollback()


@pytest.fixture
def owner_db(owner_engine, school_ids):
    """The table owner, inside school A. It has every table permission, so only RLS is left."""
    with Session(owner_engine) as db:
        set_school(db, school_ids[A])
        yield db
        db.rollback()


def assert_blocked_by_rls(db, query, **values):
    with pytest.raises(ProgrammingError, match="row-level security") as error:
        db.execute(text(query), values)
    assert isinstance(error.value.orig, InsufficientPrivilege)


def test_api_role_cannot_bypass_rls(truth):
    for role in ("edunest_app", "edunest_owner"):
        flags = truth.execute(
            "SELECT rolsuper, rolbypassrls, rolcreaterole FROM pg_roles WHERE rolname = %s",
            (role,),
        ).fetchone()
        assert flags == (False, False, False)
    owned = "SELECT count(*) FROM pg_class WHERE relowner = 'edunest_app'::regrole"
    assert truth.execute(owned).fetchone()[0] == 0
    member = "SELECT count(*) FROM pg_auth_members WHERE member = 'edunest_app'::regrole"
    assert truth.execute(member).fetchone()[0] == 0
    with Session(get_engine()) as db:
        assert db.scalar(text("SELECT current_user")) == "edunest_app"


def test_rls_is_forced_on_every_table(truth):
    rows = truth.execute(
        """SELECT relname, relrowsecurity AND relforcerowsecurity FROM pg_class
           WHERE relkind IN ('r', 'p') AND relnamespace = 'public'::regnamespace
             AND relname <> 'alembic_version'"""
    ).fetchall()
    assert {name for name, _ in rows} == set(Base.metadata.tables)
    assert all(forced for _, forced in rows)


@pytest.mark.parametrize("table", OWNED)
def test_unfiltered_read_returns_only_own_school(app_db, value, school_ids, table):
    own = value(f"SELECT count(*) FROM {table} WHERE school_id = %s", school_ids[A])
    everyone = value(f"SELECT count(*) FROM {table}")
    seen = app_db.execute(text(f"SELECT school_id FROM {table}")).scalars().all()
    assert set(seen) == {school_ids[A]}
    assert len(seen) == own < everyone  # other schools do have rows to leak


@pytest.mark.parametrize("table", OWNED)
def test_asking_for_the_other_school_returns_nothing(app_db, school_ids, table):
    query = text(f"SELECT count(*) FROM {table} WHERE school_id = :b")
    assert app_db.scalar(query, {"b": school_ids[B]}) == 0


def test_only_own_school_row_is_visible(app_db, school_ids):
    assert app_db.execute(text("SELECT id FROM schools")).scalars().all() == [school_ids[A]]


@pytest.mark.parametrize("table", ["schools", *OWNED])
def test_no_school_set_means_no_rows(owner_engine, table):
    with Session(get_engine()) as db:
        assert db.scalar(text(f"SELECT count(*) FROM {table}")) == 0


@pytest.mark.parametrize("table", OWNED)
def test_owner_cannot_change_the_other_school(owner_db, school_ids, table):
    b = {"b": school_ids[B]}
    update = text(f"UPDATE {table} SET school_id = school_id WHERE school_id = :b")
    assert owner_db.execute(update, b).rowcount == 0
    delete = text(f"DELETE FROM {table} WHERE school_id = :b")
    assert owner_db.execute(delete, b).rowcount == 0


@pytest.mark.parametrize("table", OWNED)
def test_rows_cannot_be_moved_into_the_other_school(owner_db, school_ids, table):
    assert_blocked_by_rls(owner_db, f"UPDATE {table} SET school_id = :b", b=school_ids[B])


@pytest.mark.parametrize("table", WRITABLE)
def test_api_role_unfiltered_writes_touch_only_own_school(app_db, value, school_ids, table):
    own = value(f"SELECT count(*) FROM {table} WHERE school_id = %s", school_ids[A])
    other = value(f"SELECT count(*) FROM {table} WHERE school_id = %s", school_ids[B])
    assert app_db.execute(text(f"UPDATE {table} SET school_id = school_id")).rowcount == own
    assert app_db.execute(text(f"DELETE FROM {table}")).rowcount == own
    # Same transaction, seen from the other school: nothing there was deleted.
    set_school(app_db, school_ids[B])
    assert app_db.scalar(text(f"SELECT count(*) FROM {table}")) == other > 0


def test_api_role_cannot_insert_for_the_other_school(app_db, value, school_ids):
    student = value("SELECT min(id) FROM students WHERE school_id = %s", school_ids[B])
    assert_blocked_by_rls(
        app_db,
        "INSERT INTO attendance (school_id, student_id, day, status) "
        "VALUES (:b, :student, '2026-12-25', 'present')",
        b=school_ids[B],
        student=student,
    )


def test_own_row_cannot_point_at_the_other_schools_student(app_db, value, school_ids):
    student = value("SELECT min(id) FROM students WHERE school_id = %s", school_ids[B])
    query = text(
        "INSERT INTO attendance (school_id, student_id, day, status) "
        "VALUES (:a, :student, '2026-12-25', 'present')"
    )
    with pytest.raises(IntegrityError) as error:
        app_db.execute(query, {"a": school_ids[A], "student": student})
    assert isinstance(error.value.orig, ForeignKeyViolation)


@pytest.mark.parametrize(
    "table",
    [
        "schools",
        "users",
        "students",
        "classes",
        "subjects",
        "changes",
        "risk_records",
        "notice_chunks",
    ],
)
def test_api_role_has_no_write_permission_where_it_needs_none(app_db, table):
    with pytest.raises(ProgrammingError, match="permission denied"):
        app_db.execute(text(f"DELETE FROM {table}"))


def test_school_setting_does_not_stay_on_a_pooled_connection(owner_engine, school_ids):
    with get_engine().connect() as connection:
        connection.execute(
            text("SELECT set_config('app.school_id', :a, true)"), {"a": str(school_ids[A])}
        )
        assert connection.scalar(text("SELECT count(*) FROM students")) > 0
        connection.commit()
        assert connection.scalar(text("SELECT count(*) FROM students")) == 0


def test_login_lookup_shows_one_user_and_then_closes(owner_engine):
    email = f"admin@{B}.example"
    with Session(get_engine()) as db:
        with lookup(db, "app.login_email", email):
            assert db.scalars(select(User.email)).all() == [email]
        assert db.scalars(select(User.email)).all() == []


# The same proof through the API


def test_api_stays_safe_when_code_forgets_its_school_filter(client_for, value, monkeypatch):
    monkeypatch.setattr(scope, "students", lambda user: select(Student))
    monkeypatch.setattr(scope, "classes", lambda user: select(SchoolClass))
    seen = client_for("admin", A).get("/api/students").json()
    slug = "SELECT count(*) FROM students s JOIN schools c ON c.id = s.school_id WHERE c.slug = %s"
    assert len(seen) == value(slug, A) < value("SELECT count(*) FROM students")
    other = value(slug.replace("count(*)", "min(s.id)"), B)
    assert client_for("admin", A).get(f"/api/students/{other}").status_code == 404
    assert client_for("admin", B).get(f"/api/students/{other}").status_code == 200


@pytest.mark.parametrize("login", ["admin", "teacher1", "parent1"])
def test_api_hides_the_other_schools_records(client_for, value, school_ids, login):
    b = school_ids[B]
    student = value("SELECT min(id) FROM students WHERE school_id = %s", b)
    class_id = value("SELECT min(id) FROM classes WHERE school_id = %s", b)
    notice = value("SELECT max(id) FROM notices WHERE school_id = %s AND audience = 'all'", b)
    client = client_for(login, A)
    urls = [
        f"students/{student}",
        f"students/{student}/attendance",
        f"students/{student}/results",
        f"classes/{class_id}/timetable",
        f"notices/{notice}",
    ]
    if login != "parent1":  # parents get 403 here before any lookup
        urls += [
            f"classes/{class_id}/students",
            f"classes/{class_id}/attendance?day=2026-07-01",
            f"students/{student}/risk",
            f"classes/{class_id}/risk",
        ]
    for url in urls:
        assert client.get(f"/api/{url}").status_code == 404, url
    assert client.get("/api/school").json()["id"] == school_ids[A]


def test_api_refuses_writes_to_the_other_school(client_for, truth, value, school_ids):
    b, admin = school_ids[B], client_for("admin", A)
    student = value("SELECT min(id) FROM students WHERE school_id = %s", b)
    class_id = value("SELECT min(id) FROM classes WHERE school_id = %s", b)
    subject = value("SELECT min(id) FROM subjects WHERE school_id = %s", b)
    notice = value("SELECT min(id) FROM notices WHERE school_id = %s", b)
    snapshot = """SELECT (SELECT md5(string_agg(t::text, '|' ORDER BY id)) FROM attendance t
                          WHERE school_id = %(b)s),
                         (SELECT md5(string_agg(t::text, '|' ORDER BY id)) FROM exam_results t
                          WHERE school_id = %(b)s),
                         (SELECT md5(string_agg(t::text, '|' ORDER BY id)) FROM notices t
                          WHERE school_id = %(b)s)"""
    before = truth.execute(snapshot, {"b": b}).fetchone()
    entries = [{"student_id": student, "status": "absent"}]
    result = {
        "student_id": student,
        "subject_id": subject,
        "exam_name": "Mid-Term",
        "exam_date": "2026-09-21",
        "marks": 0,
        "max_marks": 80,
    }
    targeted = {"title": "T", "body": "B", "audience": "all", "class_id": class_id}
    responses = [
        admin.put(
            f"/api/classes/{class_id}/attendance", json={"day": "2026-07-01", "entries": entries}
        ),
        admin.put("/api/results", json=result),
        admin.post("/api/notices", json=targeted),
        admin.delete(f"/api/notices/{notice}"),
    ]
    assert [response.status_code for response in responses] == [404] * 4
    assert None not in before
    assert truth.execute(snapshot, {"b": b}).fetchone() == before
