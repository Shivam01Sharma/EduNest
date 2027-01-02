"""What each staff level may read and change, and that access follows an assignment at once.

Demo school: teacher1 is class teacher of 9-A and teaches English in 9-A and 9-B. head2 heads
Mathematics and computing and teaches no class."""

import datetime as dt

import pytest

from app import scope
from app.clock import school_today
from app.routers import records, timetable
from tests.agent_fakes import need, plan
from tests.conftest import A, B

MONDAY = dt.date(2027, 1, 4)


@pytest.fixture(scope="module")
def ids(truth, school_ids):
    school = school_ids[A]

    def pairs(query):
        return dict(truth.execute(query, (school,)).fetchall())

    return {
        "class": pairs("SELECT grade || '-' || section, id FROM classes WHERE school_id = %s"),
        "subject": pairs("SELECT code, id FROM subjects WHERE school_id = %s"),
        "user": pairs(
            "SELECT split_part(email, '@', 1), id FROM users WHERE school_id = %s "
            "AND email IS NOT NULL"
        ),
        "student": pairs(
            "SELECT c.grade || '-' || c.section, min(s.id) FROM students s "
            "JOIN classes c ON c.id = s.class_id WHERE s.school_id = %s GROUP BY 1"
        ),
    }


@pytest.fixture
def monday(monkeypatch):
    for module in (scope, records, timetable):
        monkeypatch.setattr(module, "school_today", lambda: MONDAY)


def subjects_seen(client, student):
    return {row["subject_id"] for row in client.get(f"/api/students/{student}/results").json()}


def test_principal_and_vice_principal_read_everything(client_for, ids, value, school_ids):
    for login in ("principal", "viceprincipal"):
        client = client_for(login)
        for path, table in (
            ("students", "students"),
            ("classes", "classes"),
            ("notices", "notices"),
            ("users", "users"),
            ("parent-links", "parent_links"),
            ("teacher-assignments", "teacher_assignments"),
            ("timetable", "timetable_slots"),
        ):
            expected = value(f"SELECT count(*) FROM {table} WHERE school_id = %s", school_ids[A])
            assert len(client.get(f"/api/{path}").json()) == expected > 0, path
        student = ids["student"]["10-A"]
        assert len(subjects_seen(client, student)) == 6
        assert client.get(f"/api/students/{student}/risk").status_code == 200
        assert client.get("/api/early-bell").json()["classes"] == ["9-A", "9-B", "10-A", "10-B"]


def test_principal_changes_nothing(client_for, ids):
    client, place = client_for("principal"), ids["class"]["9-A"]
    entry = {"student_id": ids["student"]["9-A"], "status": "absent"}
    mark = {
        "student_id": ids["student"]["9-A"],
        "subject_id": ids["subject"]["ENG"],
        "exam_name": "Mid-Term",
        "exam_date": "2026-09-21",
        "marks": 1,
        "max_marks": 80,
    }
    lesson = {"subject_id": ids["subject"]["ENG"], "teacher_id": ids["user"]["teacher1"]}
    settings = {"academic_year": "2027-28", "week_days": 5, "periods": []}
    for method, path, body, code in (
        ("put", f"classes/{place}/attendance", {"day": "2026-12-14", "entries": [entry]}, 404),
        ("put", "results", mark, 403),
        ("post", "notices", {"title": "T", "body": "B", "audience": "all"}, 403),
        ("post", "classes", {"grade": 8, "section": "A"}, 403),
        ("patch", f"classes/{place}", {"grade": 8, "section": "A"}, 403),
        ("put", f"classes/{place}/subjects/{ids['subject']['ENG']}", {"teacher_id": None}, 403),
        ("put", f"classes/{place}/timetable/1/1", lesson, 403),
        ("delete", f"classes/{place}/timetable/1/1", None, 403),
        ("put", "school/settings", settings, 403),
        ("delete", "school/logo", None, 403),
        ("post", "subjects", {"code": "ART", "name": "Art"}, 403),
        ("post", "departments", {"name": "Arts"}, 403),
    ):
        answer = client.request(method, f"/api/{path}", json=body)
        assert answer.status_code == code, (path, answer.text)


def test_class_teacher_reads_all_subjects_and_subject_teacher_only_the_own(client_for, ids):
    teacher = client_for("teacher1")
    assert len(subjects_seen(teacher, ids["student"]["9-A"])) == 6
    assert subjects_seen(teacher, ids["student"]["9-B"]) == {ids["subject"]["ENG"]}
    assert teacher.get(f"/api/students/{ids['student']['9-B']}/risk").status_code == 200
    assert teacher.get(f"/api/classes/{ids['class']['10-A']}/teachers").status_code == 404


def test_head_reads_marks_of_the_department_but_no_risk_or_attendance(client_for, ids, truth):
    head, place, student = client_for("head2"), ids["class"]["10-A"], ids["student"]["10-A"]
    assert len(head.get("/api/classes").json()) == 4
    assert head.get(f"/api/classes/{place}/students").status_code == 200
    assert head.get(f"/api/classes/{place}/timetable").status_code == 200
    assert subjects_seen(head, student) == {ids["subject"]["MAT"], ids["subject"]["CSC"]}
    closed = [
        f"students/{student}/risk",
        f"classes/{place}/risk",
        f"students/{student}/attendance",
        f"classes/{place}/attendance?day=2026-12-14",
    ]
    for path in closed:
        assert head.get(f"/api/{path}").status_code == 404, path
    bell = head.get("/api/early-bell").json()
    assert (bell["classes"], bell["students"], bell["students_scored"]) == ([], [], 0)
    entry = {"student_id": student, "status": "absent"}
    body = {"day": "2026-12-14", "entries": [entry]}
    assert head.put(f"/api/classes/{place}/attendance", json=body).status_code == 404
    # A head who also teaches the class is a teacher of that class, and only of that one.
    truth.execute(
        """INSERT INTO teacher_assignments (school_id, teacher_id, class_id, subject_id)
           SELECT school_id, %s, %s, id FROM subjects WHERE id = %s""",
        (ids["user"]["head2"], place, ids["subject"]["MAT"]),
    )
    try:
        for path in closed:
            assert head.get(f"/api/{path}").status_code == 200, path
        assert head.get(f"/api/students/{ids['student']['9-A']}/risk").status_code == 404
        bell = head.get("/api/early-bell").json()
        assert bell["classes"] == ["10-A"]
        assert {row["class_name"] for row in bell["students"]} <= {"10-A"}
    finally:
        truth.execute(
            "DELETE FROM teacher_assignments WHERE teacher_id = %s", (ids["user"]["head2"],)
        )


@pytest.mark.parametrize("tool", ["student_risk", "class_risk", "attendance"])
def test_the_assistant_gives_a_head_no_risk_through_the_department(ask, truth, ids, tool):
    name = truth.execute(
        "SELECT full_name FROM students WHERE id = %s", (ids["student"]["10-A"],)
    ).fetchone()[0]
    about = {"class_name": "10-A"} | ({} if tool == "class_risk" else {"student": name})
    done = ask("head2", plan(need(tool, **about)))
    assert done["outcome"] == "refuse"
    assert "cannot see this" in done["answer"]


def test_the_assistant_does_not_compare_subjects_it_leaves_out(ask, truth, ids):
    from app.agent import tools

    row = truth.execute(
        "SELECT full_name FROM students WHERE id = %s", (ids["student"]["9-B"],)
    ).fetchone()
    seen = {}
    real = tools.RECORD_TOOLS["results"]

    def spy(ctx, wish):
        seen["data"] = real(ctx, wish).data
        return real(ctx, wish)

    tools.RECORD_TOOLS["results"] = spy
    try:
        ask("teacher1", plan(need("results", student=row[0], class_name="9-B")))
    finally:
        tools.RECORD_TOOLS["results"] = real
    assert {line["subject"] for line in seen["data"]["results"]} == {"English"}
    assert "by_exam" not in seen["data"]
    assert "left_out" in seen["data"]


def test_access_follows_an_assignment_at_once(client_for, ids, column):
    """Social Science in 9-A goes from teacher9 to teacher10 and back."""
    admin, new, old = client_for("admin"), client_for("teacher10"), client_for("teacher9")
    student, subject = ids["student"]["9-A"], ids["subject"]["SST"]
    url = f"/api/classes/{ids['class']['9-A']}/subjects/{subject}"
    marks = admin.get(f"/api/students/{student}/results").json()
    clash = admin.put(url, json={"teacher_id": ids["user"]["teacher2"]})
    assert clash.status_code == 409  # teaches English in 10-A at the same time
    assert " teaches 10-A at " in clash.json()["detail"]
    assert "Remove them" in admin.put(url, json={"teacher_id": None}).json()["detail"]
    assert old.get(f"/api/students/{student}").status_code == 200
    assert new.get(f"/api/students/{student}").status_code == 404
    assert admin.put(url, json={"teacher_id": ids["user"]["teacher10"]}).status_code == 204
    assert new.get(f"/api/students/{student}").status_code == 200
    assert subjects_seen(new, student) == {subject}
    assert old.get(f"/api/students/{student}").status_code == 404
    lessons = (
        "SELECT DISTINCT teacher_id FROM timetable_slots WHERE class_id = %s AND subject_id = %s"
    )
    assert column(lessons, ids["class"]["9-A"], subject) == [ids["user"]["teacher10"]]
    assert admin.get(f"/api/students/{student}/results").json() == marks
    assert admin.put(url, json={"teacher_id": ids["user"]["teacher9"]}).status_code == 204


def test_the_timetable_refuses_and_explains_a_clash(client_for, ids, truth):
    admin, place = client_for("admin"), ids["class"]["9-A"]
    weekday, period, name = truth.execute(
        """SELECT t.weekday, t.period, u.full_name FROM timetable_slots t
           JOIN users u ON u.id = t.teacher_id
           WHERE t.class_id = %s AND t.teacher_id = %s ORDER BY 1, 2 LIMIT 1""",
        (ids["class"]["9-B"], ids["user"]["teacher1"]),
    ).fetchone()
    url = f"/api/classes/{place}/timetable/{weekday}/{period}"
    lesson = {"subject_id": ids["subject"]["ENG"], "teacher_id": ids["user"]["teacher1"]}
    busy = admin.put(url, json=lesson)
    assert busy.status_code == 409
    assert busy.json()["detail"].startswith("9-A already has ")
    old = next(
        row
        for row in admin.get("/api/timetable").json()
        if (row["class_id"], row["weekday"], row["period"]) == (place, weekday, period)
    )
    assert admin.delete(url).status_code == 204
    clash = admin.put(url, json=lesson)
    assert clash.status_code == 409
    assert clash.json()["detail"].startswith(f"{name} teaches 9-B at ")
    other = {"subject_id": ids["subject"]["ENG"], "teacher_id": ids["user"]["teacher3"]}
    assert "does not teach English in 9-A" in admin.put(url, json=other).json()["detail"]
    assert admin.put(url.replace(f"/{period}", "/12"), json=lesson).status_code == 422
    back = {key: old[key] for key in ("subject_id", "teacher_id")}
    assert admin.put(url, json=back).status_code == 204


def test_a_substitute_gets_the_class_for_that_day_only(client_for, ids, truth, monday, monkeypatch):
    """Somebody who does not teach 10-A takes one of its Monday lessons."""
    admin, place = client_for("admin"), ids["class"]["10-A"]
    period, login = truth.execute(
        """SELECT t.period, split_part(u.email, '@', 1) FROM timetable_slots t, users u
           WHERE t.class_id = %(c)s AND t.weekday = 1 AND u.school_id = t.school_id
             AND u.email LIKE 'teacher%%'
             AND NOT EXISTS (SELECT 1 FROM teacher_assignments a
                             WHERE a.teacher_id = u.id AND a.class_id = %(c)s)
             AND NOT EXISTS (SELECT 1 FROM timetable_slots b WHERE b.teacher_id = u.id
                             AND b.weekday = 1 AND b.period = t.period) LIMIT 1""",
        {"c": place},
    ).fetchone()
    substitute, student = client_for(login), ids["student"]["10-A"]
    assert substitute.get(f"/api/classes/{place}/students").status_code == 404
    body = {
        "day": MONDAY.isoformat(),
        "class_id": place,
        "period": period,
        "substitute_id": ids["user"][login],
    }
    created = admin.post("/api/substitutions", json=body)
    assert created.status_code == 201, created.text
    assert admin.post("/api/substitutions", json=body).status_code == 409
    url = f"/api/classes/{place}"
    assert substitute.get(f"{url}/students").status_code == 200
    day = {"day": MONDAY.isoformat(), "entries": [{"student_id": student, "status": "present"}]}
    assert substitute.put(f"{url}/attendance", json=day).status_code == 204
    assert substitute.get(f"{url}/attendance", params={"day": MONDAY}).status_code == 200
    for path in (
        f"classes/{place}/risk",
        f"students/{student}/risk",
        f"students/{student}/attendance",
        f"classes/{place}/attendance?day=2026-12-14",
    ):
        assert substitute.get(f"/api/{path}").status_code == 404, path
    assert subjects_seen(substitute, student) == set()
    earlier = day | {"day": "2026-12-14"}
    assert substitute.put(f"{url}/attendance", json=earlier).status_code == 404
    monkeypatch.setattr(scope, "school_today", lambda: MONDAY + dt.timedelta(days=1))
    assert substitute.get(f"{url}/students").status_code == 404
    monkeypatch.setattr(scope, "school_today", lambda: MONDAY)
    assert admin.delete(f"/api/substitutions/{created.json()['id']}").status_code == 204
    assert substitute.get(f"{url}/students").status_code == 404
    truth.execute("DELETE FROM attendance WHERE day = %s", (MONDAY,))


def test_a_busy_or_same_teacher_cannot_be_the_substitute(client_for, ids, truth, monday):
    admin, place = client_for("admin"), ids["class"]["9-A"]
    period, teacher, busy = truth.execute(
        """SELECT a.period, a.teacher_id, b.teacher_id FROM timetable_slots a
           JOIN timetable_slots b ON b.weekday = a.weekday AND b.period = a.period
                AND b.school_id = a.school_id AND b.class_id <> a.class_id
           WHERE a.class_id = %s AND a.weekday = 1 LIMIT 1""",
        (place,),
    ).fetchone()
    body = {"day": MONDAY.isoformat(), "class_id": place, "period": period}
    for who, words in ((teacher, "is the teacher of this lesson"), (busy, " teaches ")):
        answer = admin.post("/api/substitutions", json=body | {"substitute_id": who})
        assert answer.status_code == 409
        assert words in answer.json()["detail"]
    sunday = body | {"day": "2027-01-10", "substitute_id": busy}
    assert "has no lesson" in admin.post("/api/substitutions", json=sunday).json()["detail"]
    past = body | {"day": "2026-12-14", "substitute_id": busy}
    assert admin.post("/api/substitutions", json=past).status_code == 422


def test_level_and_class_teacher_change_access_at_once(client_for, ids):
    admin, teacher = client_for("admin"), client_for("teacher11")
    student = ids["student"]["10-A"]
    assert teacher.get(f"/api/students/{student}").status_code == 404
    url = f"/api/users/{ids['user']['teacher11']}"
    row = next(r for r in admin.get("/api/users").json() if r["id"] == ids["user"]["teacher11"])
    body = {"full_name": row["full_name"], "email": row["email"]}
    assert admin.patch(url, json=body | {"level": "vice_principal"}).status_code == 200
    assert teacher.get(f"/api/students/{student}/risk").status_code == 200
    assert admin.patch(url, json=body).json()["level"] is None
    assert teacher.get(f"/api/students/{student}/risk").status_code == 404
    parent = ids["user"]["parent2"]
    assert (
        admin.patch(
            f"/api/users/{parent}", json={"full_name": "Kiran Test", "level": "principal"}
        ).status_code
        == 422
    )
    place = f"/api/classes/{ids['class']['10-A']}"
    own = {"grade": 10, "section": "A"}
    chosen = own | {"class_teacher_id": ids["user"]["teacher11"]}
    assert admin.patch(place, json=chosen).status_code == 200
    assert len(subjects_seen(teacher, student)) == 6
    chosen = own | {"class_teacher_id": ids["user"]["teacher2"]}
    assert admin.patch(place, json=chosen).status_code == 200
    assert teacher.get(f"/api/students/{student}").status_code == 404


def test_today_is_the_school_day():
    assert scope.school_today is school_today


def test_other_schools_people_cannot_get_a_level_or_a_class(client_for, ids, value, school_ids):
    admin = client_for("admin")
    other = value(
        "SELECT min(id) FROM users WHERE school_id = %s AND role = 'teacher'", school_ids[B]
    )
    place = ids["class"]["9-A"]
    subject = ids["subject"]["ENG"]
    for method, path, body in (
        ("patch", f"classes/{place}", {"grade": 9, "section": "A", "class_teacher_id": other}),
        ("put", f"classes/{place}/subjects/{subject}", {"teacher_id": other}),
        ("post", "departments", {"name": "Arts", "head_id": other}),
        ("put", f"classes/{place}/timetable/1/1", {"subject_id": subject, "teacher_id": other}),
    ):
        assert admin.request(method, f"/api/{path}", json=body).status_code == 404, path
