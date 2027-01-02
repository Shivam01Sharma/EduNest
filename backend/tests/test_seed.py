"""The demo data is repeatable, clearly labelled and believable."""

import pytest

from app.models import Base
from app.seed import seed
from tests.conftest import PASSWORD, WordEmbeddings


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
    empty = {table for table, content in before.items() if content is None}
    assert empty <= {
        "chats",
        "chat_messages",
        "changes",
        "school_logos",
        "substitutions",
    }  # filled only by using the app
    with pytest.raises(SystemExit, match="--reset"):
        seed(owner_engine, PASSWORD, embedder=WordEmbeddings())
    seed(owner_engine, PASSWORD, reset=True, embedder=WordEmbeddings())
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


def test_each_school_has_about_60_searchable_notices(truth):
    rows = truth.execute(
        """SELECT count(*), count(DISTINCT title), count(replaces_id), sum(least(parts, 1)),
                  bool_or(body LIKE '%[[%' OR body LIKE '%|%')
           FROM (SELECT n.*, (SELECT count(*) FROM notice_chunks c WHERE c.notice_id = n.id) parts
                 FROM notices n) x GROUP BY school_id"""
    ).fetchall()
    assert rows == [(58, 58, 13, 58, False)] * 3


def test_the_same_notice_has_different_facts_in_each_school(column):
    bodies = column("SELECT body FROM notices WHERE title = 'Fourth quarter fee'")
    assert len(set(bodies)) == 3


def test_a_newer_notice_replaces_an_older_one_for_the_same_readers(value):
    wrong = """SELECT count(*) FROM notices new JOIN notices old ON old.id = new.replaces_id
               WHERE new.published_on <= old.published_on OR new.audience <> old.audience
                  OR new.class_id IS DISTINCT FROM old.class_id"""
    assert value(wrong) == 0
