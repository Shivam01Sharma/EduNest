"""What each role can and cannot see or change inside its own school."""

import pytest

from tests.conftest import A


@pytest.fixture(scope="module")
def ids(column, school_ids):
    """teacher1 teaches English in classes 9-A and 9-B only."""
    school = school_ids[A]
    classes = column("SELECT id FROM classes WHERE school_id = %s ORDER BY id", school)
    return {
        "own_class": classes[0],
        "other_class": classes[2],
        "own_students": column(
            "SELECT id FROM students WHERE class_id = ANY(%s) ORDER BY id", classes[:2]
        ),
        "other_student": column("SELECT id FROM students WHERE class_id = %s", classes[2])[0],
        "subjects": column("SELECT id FROM subjects WHERE school_id = %s ORDER BY id", school),
    }


@pytest.fixture(scope="module")
def family(truth, school_ids):
    """A parent with two children, and a student who is not their child."""
    login, children = truth.execute(
        """SELECT split_part(u.email, '@', 1), array_agg(p.student_id ORDER BY p.student_id)
           FROM parent_links p JOIN users u ON u.id = p.parent_id
           WHERE p.school_id = %s GROUP BY u.id HAVING count(*) = 2 ORDER BY u.id LIMIT 1""",
        (school_ids[A],),
    ).fetchone()
    other = truth.execute(
        "SELECT min(id) FROM students WHERE school_id = %s AND id <> ALL(%s)",
        (school_ids[A], children),
    ).fetchone()[0]
    return login, children, other


def student_ids(response):
    assert response.status_code == 200, response.text
    return sorted(row["id"] for row in response.json())


# Admin


def test_admin_sees_the_whole_school(client_for, value, school_ids):
    admin, school = client_for("admin"), school_ids[A]
    for path, table in (
        ("students", "students"),
        ("classes", "classes"),
        ("subjects", "subjects"),
        ("users", "users"),
        ("parent-links", "parent_links"),
        ("teacher-assignments", "teacher_assignments"),
        ("notices", "notices"),
    ):
        expected = value(f"SELECT count(*) FROM {table} WHERE school_id = %s", school)
        assert len(admin.get(f"/api/{path}").json()) == expected > 0, path
    assert admin.get("/api/school").json()["is_demo"] is True


def test_admin_can_filter_users_and_never_sees_hashes(client_for):
    response = client_for("admin").get("/api/users", params={"role": "teacher"})
    assert len(response.json()) == 17  # 12, principal, vice principal and 3 heads
    assert "hash" not in response.text
    assert "argon2" not in response.text


def test_admin_creates_and_deletes_a_notice(client_for):
    admin = client_for("admin")
    body = {"title": " Test ", "body": "Text", "audience": "teachers"}
    created = admin.post("/api/notices", json=body)
    assert created.status_code == 201
    notice = created.json()
    assert notice["title"] == "Test"
    assert notice["is_demo"] is True
    url = f"/api/notices/{notice['id']}"
    assert client_for("teacher1").get(url).status_code == 200
    assert client_for("parent1").get(url).status_code == 404
    assert admin.delete(url).status_code == 204
    assert admin.get(url).status_code == 404


def test_school_id_in_a_request_body_is_rejected(client_for, school_ids):
    body = {"title": "T", "body": "B", "audience": "all", "school_id": 2}
    assert client_for("admin").post("/api/notices", json=body).status_code == 422


# Teacher


def test_teacher_sees_only_own_classes_and_students(client_for, ids):
    teacher = client_for("teacher1")
    assert len(teacher.get("/api/classes").json()) == 2
    assert student_ids(teacher.get("/api/students")) == ids["own_students"]
    assert len(teacher.get("/api/teacher-assignments").json()) == 2


def test_teacher_can_read_records_of_own_class(client_for, ids):
    teacher, student = client_for("teacher1"), ids["own_students"][0]
    attendance = teacher.get(f"/api/students/{student}/attendance").json()
    summary = attendance["summary"]
    total = summary["present"] + summary["late"] + summary["absent"]
    assert total == len(attendance["records"]) > 100
    expected = round(100 * (summary["present"] + summary["late"]) / total, 1)
    assert summary["attended_percent"] == expected
    assert len(teacher.get(f"/api/students/{student}/results").json()) == 18
    assert len(teacher.get(f"/api/classes/{ids['own_class']}/timetable").json()) == 30
    assert len(teacher.get(f"/api/classes/{ids['own_class']}/students").json()) == 31


def test_teacher_cannot_reach_other_classes(client_for, ids):
    teacher, student, other = client_for("teacher1"), ids["other_student"], ids["other_class"]
    for url in (
        f"students/{student}",
        f"students/{student}/attendance",
        f"students/{student}/results",
        f"classes/{other}/students",
        f"classes/{other}/timetable",
        f"classes/{other}/attendance?day=2026-07-01",
    ):
        assert teacher.get(f"/api/{url}").status_code == 404, url


def test_teacher_cannot_use_admin_endpoints(client_for):
    teacher = client_for("teacher1")
    assert teacher.get("/api/users").status_code == 403
    assert teacher.get("/api/parent-links").status_code == 403
    body = {"title": "T", "body": "B", "audience": "all"}
    assert teacher.post("/api/notices", json=body).status_code == 403
    assert teacher.delete("/api/notices/1").status_code == 403


def test_teacher_marks_and_corrects_attendance(client_for, ids):
    teacher, student = client_for("teacher1"), ids["own_students"][0]
    url, day = f"/api/classes/{ids['own_class']}/attendance", "2026-12-19"
    for status in ("absent", "late"):
        body = {"day": day, "entries": [{"student_id": student, "status": status}]}
        assert teacher.put(url, json=body).status_code == 204
        saved = teacher.get(url, params={"day": day}).json()
        assert saved == [{"student_id": student, "day": day, "status": status}]


@pytest.mark.parametrize(
    ("class_key", "student_key", "day", "expected"),
    [
        ("other_class", "other_student", "2026-12-19", 404),
        ("own_class", "other_student", "2026-12-19", 404),
        ("own_class", "own_student", "2999-01-01", 422),
    ],
)
def test_bad_attendance_is_refused(client_for, ids, class_key, student_key, day, expected):
    student = ids["own_students"][0] if student_key == "own_student" else ids[student_key]
    body = {"day": day, "entries": [{"student_id": student, "status": "absent"}]}
    url = f"/api/classes/{ids[class_key]}/attendance"
    assert client_for("teacher1").put(url, json=body).status_code == expected


def test_teacher_saves_marks_only_for_own_subject_and_class(client_for, ids):
    teacher = client_for("teacher1")
    body = {
        "student_id": ids["own_students"][0],
        "subject_id": ids["subjects"][0],
        "exam_name": "Class Quiz",
        "exam_date": "2026-12-01",
        "marks": 7.5,
        "max_marks": 10,
    }
    assert teacher.put("/api/results", json=body).json() == body
    assert teacher.put("/api/results", json=body | {"marks": 8}).json()["marks"] == 8
    other_subject = body | {"subject_id": ids["subjects"][1]}
    assert teacher.put("/api/results", json=other_subject).status_code == 403
    other_student = body | {"student_id": ids["other_student"]}
    assert teacher.put("/api/results", json=other_student).status_code == 404
    assert teacher.put("/api/results", json=body | {"marks": 11}).status_code == 422


# Parent


def test_parent_sees_only_own_children(client_for, family):
    login, children, other = family
    parent = client_for(login)
    assert student_ids(parent.get("/api/students")) == children
    for child in children:
        for part in ("", "/attendance", "/results"):
            assert parent.get(f"/api/students/{child}{part}").status_code == 200
    for part in ("", "/attendance", "/results"):
        assert parent.get(f"/api/students/{other}{part}").status_code == 404


def test_parent_sees_only_own_childrens_class_timetable(client_for, column, family, school_ids):
    login, children, _ = family
    own = set(column("SELECT class_id FROM students WHERE id = ANY(%s)", children))
    parent = client_for(login)
    assert {row["id"] for row in parent.get("/api/classes").json()} == own
    for class_id in column("SELECT id FROM classes WHERE school_id = %s", school_ids[A]):
        expected = 200 if class_id in own else 404
        assert parent.get(f"/api/classes/{class_id}/timetable").status_code == expected


def test_parent_cannot_use_staff_endpoints_or_write(client_for, value, family):
    login, children, _ = family
    parent = client_for(login)
    class_id = value("SELECT class_id FROM students WHERE id = %s", children[0])
    for url in (
        "users",
        "parent-links",
        "teacher-assignments",
        f"classes/{class_id}/students",
        f"classes/{class_id}/attendance?day=2026-07-01",
    ):
        assert parent.get(f"/api/{url}").status_code == 403, url
    attendance = {
        "day": "2026-07-01",
        "entries": [{"student_id": children[0], "status": "present"}],
    }
    result = {
        "student_id": children[0],
        "subject_id": 1,
        "exam_name": "Mid-Term",
        "exam_date": "2026-09-21",
        "marks": 80,
        "max_marks": 80,
    }
    notice = {"title": "T", "body": "B", "audience": "all"}
    assert parent.put(f"/api/classes/{class_id}/attendance", json=attendance).status_code == 403
    assert parent.put("/api/results", json=result).status_code == 403
    assert parent.post("/api/notices", json=notice).status_code == 403


# Notices by audience


def test_notices_reach_only_their_audience(client_for, truth, school_ids, ids):
    in_class, elsewhere = (
        truth.execute(
            f"""SELECT split_part(min(u.email), '@', 1) FROM users u
                WHERE u.school_id = %s AND u.role = 'parent' AND {test} EXISTS (
                    SELECT 1 FROM parent_links p JOIN students s ON s.id = p.student_id
                    WHERE p.parent_id = u.id AND s.class_id = %s)""",
            (school_ids[A], ids["own_class"]),
        ).fetchone()[0]
        for test in ("", "NOT")
    )

    def titles(login):
        return {row["title"] for row in client_for(login).get("/api/notices").json()}

    def expected(audience, class_id=None):
        rows = truth.execute(
            """SELECT title FROM notices WHERE school_id = %s AND audience = ANY(%s)
               AND (class_id IS NULL OR class_id = %s)""",
            (school_ids[A], ["all", audience], class_id),
        )
        return {row[0] for row in rows}

    assert titles("teacher1") == expected("teachers")
    assert "Unit Test 2 marks entry" in titles("teacher1") - titles(elsewhere)
    assert "Fourth quarter fee" in titles(elsewhere) - titles("teacher1")
    assert "Class 9-A visit" in titles(in_class) - titles(elsewhere)
    assert titles(in_class) >= expected("parents", ids["own_class"])
    assert expected("parents") <= titles(elsewhere)
