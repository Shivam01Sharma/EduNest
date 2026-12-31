"""The demo data is repeatable, clearly labelled and believable."""

import pytest

from app.models import Base
from app.seed import seed
from tests.conftest import PASSWORD


def fingerprint(truth):
    """Hash of every table. Password hashes are salted, so they are left out."""
    result = {}
    for table in sorted(set(Base.metadata.tables) - {"user_sessions"}):
        row = "to_jsonb(t) - 'password_hash'"
        result[table] = truth.execute(
            f"SELECT md5(string_agg(({row})::text, '|' ORDER BY id)) FROM {table} t"
        ).fetchone()[0]
    return result


def test_seed_needs_reset_to_replace_data_and_is_repeatable(owner_engine, truth):
    before = fingerprint(truth)
    assert None not in before.values()
    with pytest.raises(SystemExit, match="--reset"):
        seed(owner_engine, PASSWORD)
    seed(owner_engine, PASSWORD, reset=True)
    assert fingerprint(truth) == before


def test_three_labelled_schools_of_about_120_students(truth):
    rows = truth.execute(
        """SELECT c.is_demo, c.name, count(*) FROM schools c JOIN students s ON s.school_id = c.id
           GROUP BY c.id"""
    ).fetchall()
    assert len(rows) == 3
    assert all(is_demo and "Demo" in name and 115 <= n <= 125 for is_demo, name, n in rows)


def test_accounts_and_notices_are_demo_only(value):
    assert value("SELECT count(*) FROM users WHERE email NOT LIKE '%%.example'") == 0
    assert value("SELECT count(*) FROM notices WHERE NOT is_demo") == 0


def test_every_student_has_a_parent_and_some_share_one(value):
    orphans = """SELECT count(*) FROM students s
                 WHERE NOT EXISTS (SELECT 1 FROM parent_links p WHERE p.student_id = s.id)"""
    assert value(orphans) == 0
    shared = """SELECT count(*) FROM (
        SELECT 1 FROM parent_links GROUP BY parent_id HAVING count(*) > 1) x"""
    assert value(shared) > 10


def test_links_and_lessons_use_the_right_roles(value):
    for table, column, role in (
        ("parent_links", "parent_id", "parent"),
        ("teacher_assignments", "teacher_id", "teacher"),
        ("timetable_slots", "teacher_id", "teacher"),
    ):
        wrong = f"""SELECT count(*) FROM {table} t JOIN users u ON u.id = t.{column}
                    WHERE u.role <> '{role}'"""
        assert value(wrong) == 0, table
    unassigned = """SELECT count(*) FROM timetable_slots t WHERE NOT EXISTS (
                    SELECT 1 FROM teacher_assignments a WHERE a.teacher_id = t.teacher_id
                    AND a.class_id = t.class_id AND a.subject_id = t.subject_id)"""
    assert value(unassigned) == 0


def test_attendance_and_marks_are_believable(value):
    assert 0.88 < value("SELECT avg((status <> 'absent')::int)::float FROM attendance") < 0.97
    assert value("SELECT count(*) FROM attendance WHERE extract(isodow FROM day) > 5") == 0
    assert 55 < value("SELECT avg(100 * marks / max_marks)::float FROM exam_results") < 75
    correlation = """SELECT corr(a.rate, r.score) FROM
        (SELECT student_id, avg((status <> 'absent')::int) rate FROM attendance GROUP BY 1) a
        JOIN (SELECT student_id, avg(marks / max_marks) score FROM exam_results GROUP BY 1) r
        USING (student_id)"""
    assert 0.3 < value(correlation) < 0.9
