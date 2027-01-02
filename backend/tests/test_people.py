"""IDs: who may create them, login names, starting passwords, limits and files of many people."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, ProgrammingError
from sqlalchemy.orm import Session

from app.db import get_engine, set_school
from app.main import app
from app.routers.auth import login_limit
from tests.conftest import PASSWORD, A, B


@pytest.fixture(autouse=True)
def no_old_tries():
    login_limit.clear()


@pytest.fixture(scope="module")
def admin(client_for):
    return client_for("admin", A)


def add(admin, kind="teacher", name="Kiran Test", **more):
    response = admin.post("/api/people", json={"kind": kind, "full_name": name, **more})
    assert response.status_code == 201, response.text
    return response.json()


def enter(name, password):
    client = TestClient(app)
    return client, client.post("/api/auth/login", json={"email": name, "password": password})


def own_password(slip, new="a-better-password"):
    client, answer = enter(slip["login_name"], slip["starting_password"])
    assert answer.status_code == 200
    body = {"current": slip["starting_password"], "new": new}
    assert client.post("/api/auth/password", json=body).status_code == 204
    return client


@pytest.fixture
def room(truth, school_ids):
    """Plenty of IDs, and the demo limits again afterwards."""
    query = "UPDATE schools SET staff_limit = %s, student_limit = %s WHERE id = %s"
    truth.execute(query, (500, 1000, school_ids[A]))
    yield
    truth.execute(query, (20, 150, school_ids[A]))


@pytest.fixture
def class_id(value, school_ids):
    return value("SELECT min(id) FROM classes WHERE school_id = %s", school_ids[A])


def test_a_new_id_must_choose_a_password_before_anything_else(admin, room, value):
    slip = add(admin, name="Kiran D'Souza")
    assert slip["login_name"].startswith("neem-")
    client, answer = enter(slip["login_name"].upper(), slip["starting_password"])
    assert answer.json()["must_change_password"] is True
    assert client.get("/api/classes").status_code == 403
    assert client.get("/api/classes").json() == {"detail": "Choose your own password first"}
    wrong = {"current": "not this one", "new": "a-better-password"}
    assert client.post("/api/auth/password", json=wrong).status_code == 422
    for weak in ("short", slip["starting_password"]):
        body = {"current": slip["starting_password"], "new": weak}
        assert client.post("/api/auth/password", json=body).status_code == 422
    other, _ = enter(slip["login_name"], slip["starting_password"])
    body = {"current": slip["starting_password"], "new": "a-better-password"}
    assert client.post("/api/auth/password", json=body).status_code == 204
    assert client.get("/api/classes").json() == []
    assert other.get("/api/auth/me").status_code == 401  # every other session has ended
    assert enter(slip["login_name"], slip["starting_password"])[1].status_code == 401
    stored = value("SELECT password_hash FROM users WHERE login_name = %s", slip["login_name"])
    assert stored.startswith("$argon2id$")


def test_old_email_and_login_name_both_work(value):
    name = value("SELECT login_name FROM users WHERE email = %s", f"teacher3@{A}.example")
    for given in (f"teacher3@{A}.example", name):
        assert enter(given, PASSWORD)[1].json()["login_name"] == name


def test_login_name_lookup_shows_one_user_and_then_closes(owner_engine, value):
    from app.db import lookup

    name = value("SELECT min(login_name) FROM users")
    with Session(get_engine()) as db:
        with lookup(db, "app.login_name", name):
            assert db.scalars(text("SELECT login_name FROM users")).all() == [name]
        assert db.scalars(text("SELECT login_name FROM users")).all() == []


def test_wrong_passwords_are_limited_and_right_ones_are_not(value):
    name = value("SELECT login_name FROM users WHERE email = %s", f"teacher5@{A}.example")
    for _ in range(12):
        assert enter(name, PASSWORD)[1].status_code == 200
    answers = [enter(name, "wrong")[1].status_code for _ in range(9)]
    assert answers == [401] * 8 + [429]
    refused = enter(name, PASSWORD)[1]  # even the right one has to wait now
    assert refused.status_code == 429
    assert int(refused.headers["retry-after"]) > 60
    unknown = [enter("neem-9999", "wrong")[1].status_code for _ in range(9)]
    assert unknown == answers  # says nothing about which names exist
    assert enter(f"teacher6@{A}.example", PASSWORD)[1].status_code == 200


@pytest.mark.parametrize("login", ["teacher1", "principal", "parent1"])
def test_only_the_admin_creates_and_changes_ids(client_for, value, login):
    client = client_for(login)
    user = value("SELECT id FROM users WHERE email = %s", f"teacher9@{A}.example")
    for method, path, body in (
        ("post", "people", {"kind": "teacher", "full_name": "No One"}),
        ("post", "people/import", {"kind": "teacher", "text": "name\nNo One", "save": True}),
        ("patch", f"users/{user}", {"full_name": "No One"}),
        ("post", f"users/{user}/password", None),
        ("put", f"users/{user}/active", {"is_active": False}),
        ("get", "history", None),
        ("get", "id-limits", None),
    ):
        answer = client.request(method, f"/api/{path}", json=body)
        assert answer.status_code == 403, path


def test_the_admin_cannot_give_another_role_or_school(admin, school_ids):
    for extra in ({"kind": "super_admin"}, {"kind": "teacher", "school_id": school_ids[B]}):
        body = {"full_name": "No One", **extra}
        assert admin.post("/api/people", json=body).status_code == 422


def test_the_admin_cannot_touch_people_of_another_school(admin, truth, value, school_ids):
    b = school_ids[B]
    snapshot = """SELECT (SELECT md5(string_agg(t::text, '|' ORDER BY id)) FROM users t
                          WHERE school_id = %(b)s),
                         (SELECT md5(string_agg(t::text, '|' ORDER BY id)) FROM students t
                          WHERE school_id = %(b)s),
                         (SELECT md5(string_agg(t::text, '|' ORDER BY id)) FROM parent_links t
                          WHERE school_id = %(b)s)"""
    before = truth.execute(snapshot, {"b": b}).fetchone()
    user = value("SELECT max(id) FROM users WHERE school_id = %s AND role = 'parent'", b)
    student = value("SELECT min(id) FROM students WHERE school_id = %s", b)
    place = value("SELECT min(id) FROM classes WHERE school_id = %s", b)
    own = value("SELECT max(id) FROM users WHERE school_id = %s AND role = 'parent'", school_ids[A])
    for method, path, body in (
        ("patch", f"users/{user}", {"full_name": "No One"}),
        ("post", f"users/{user}/password", None),
        ("put", f"users/{user}/active", {"is_active": False}),
        ("put", f"users/{user}/children", {"student_ids": []}),
        ("put", f"users/{own}/children", {"student_ids": [student]}),
        ("patch", f"students/{student}", {"full_name": "No One", "class_id": place}),
        ("put", f"students/{student}/active", {"is_active": False}),
        ("post", "people", {"kind": "student", "full_name": "No One", "class_id": place}),
        ("post", "people", {"kind": "parent", "full_name": "No One", "child_ids": [student]}),
    ):
        assert admin.request(method, f"/api/{path}", json=body).status_code == 404, path
    assert truth.execute(snapshot, {"b": b}).fetchone() == before


def test_an_email_of_another_school_is_refused_without_saying_where(admin, room):
    body = {"kind": "teacher", "full_name": "Kiran Test", "email": f"Teacher1@{B}.example"}
    answer = admin.post("/api/people", json=body)
    assert answer.status_code == 409
    assert "lotus" not in answer.text.lower()


def test_switching_off_ends_the_login_at_once_and_it_can_come_back(admin, room):
    slip = add(admin)
    client = own_password(slip)
    url = f"/api/users/{slip['id']}/active"
    assert admin.put(url, json={"is_active": False}).json()["is_active"] is False
    assert client.get("/api/auth/me").status_code == 401
    assert enter(slip["login_name"], "a-better-password")[1].status_code == 401
    assert admin.put(url, json={"is_active": True}).status_code == 200
    assert enter(slip["login_name"], "a-better-password")[1].status_code == 200


def test_a_reset_ends_the_old_password_and_sessions(admin, room):
    slip = add(admin)
    client = own_password(slip)
    new = admin.post(f"/api/users/{slip['id']}/password").json()
    assert new["login_name"] == slip["login_name"]
    assert client.get("/api/auth/me").status_code == 401
    assert enter(slip["login_name"], "a-better-password")[1].status_code == 401
    answer = enter(slip["login_name"], new["starting_password"])[1]
    assert answer.json()["must_change_password"] is True


def test_the_last_admin_and_the_demo_accounts_are_safe(admin, room, value):
    me = admin.get("/api/auth/me").json()["user_id"]
    assert admin.put(f"/api/users/{me}/active", json={"is_active": False}).status_code == 409
    for login in ("teacher1", "parent1", "admin"):
        user = value("SELECT id FROM users WHERE email = %s", f"{login}@{A}.example")
        assert admin.put(f"/api/users/{user}/active", json={"is_active": False}).status_code == 409
        assert admin.post(f"/api/users/{user}/password").status_code == 409
        changed = {"full_name": "Kiran Test", "email": "other@school.example"}
        assert admin.patch(f"/api/users/{user}", json=changed).status_code == 409
    body = {"current": PASSWORD, "new": "a-better-password"}
    assert admin.post("/api/auth/password", json=body).status_code == 409
    # A second admin may switch off others, but never the last one that is left.
    second = add(admin, kind="admin")
    client = own_password(second)
    url = f"/api/users/{second['id']}/active"
    assert client.put(url, json={"is_active": False}).status_code == 409
    assert admin.put(url, json={"is_active": False}).status_code == 200


def test_a_student_gets_a_login_name_and_no_password_yet(admin, room, class_id, value):
    slip = add(admin, kind="student", class_id=class_id)
    assert slip["starting_password"] is None
    row = next(r for r in admin.get("/api/people/students").json() if r["id"] == slip["id"])
    last = value("SELECT max(roll_no) FROM students WHERE class_id = %s", class_id)
    assert (row["roll_no"], row["admission_no"]) == (last, slip["login_name"].upper())
    assert enter(slip["login_name"], "")[1].status_code == 401
    clash = {"kind": "student", "full_name": "Kiran Test", "class_id": class_id, "roll_no": 1}
    answer = admin.post("/api/people", json=clash)
    assert (answer.status_code, answer.json()["detail"]) == (
        409,
        "This roll number is taken in the class",
    )


def test_a_moved_student_keeps_marks_and_attendance(admin, column, value, school_ids):
    classes = column("SELECT id FROM classes WHERE school_id = %s ORDER BY id", school_ids[A])
    student = value("SELECT max(id) FROM students WHERE class_id = %s AND roll_no < 25", classes[1])
    row = next(r for r in admin.get("/api/people/students").json() if r["id"] == student)
    marks = admin.get(f"/api/students/{student}/results").json()
    days = admin.get(f"/api/students/{student}/attendance").json()
    body = {"full_name": row["full_name"], "class_id": classes[2]}
    assert admin.patch(f"/api/students/{student}", json=body).json()["class_id"] == classes[2]
    assert admin.get(f"/api/students/{student}/results").json() == marks != []
    assert admin.get(f"/api/students/{student}/attendance").json() == days
    back = body | {"class_id": classes[1], "roll_no": row["roll_no"]}
    assert admin.patch(f"/api/students/{student}", json=back).status_code == 200


def test_a_student_who_left_is_hidden_from_teachers_and_parents(
    admin, client_for, truth, school_ids
):
    student, parent = truth.execute(
        """SELECT s.id, split_part(u.email, '@', 1) FROM students s
           JOIN parent_links p ON p.student_id = s.id JOIN users u ON u.id = p.parent_id
           WHERE s.school_id = %s AND NOT u.is_fixed AND s.class_id =
                 (SELECT min(id) FROM classes WHERE school_id = s.school_id) LIMIT 1""",
        (school_ids[A],),
    ).fetchone()
    url = f"/api/students/{student}"
    assert admin.put(f"{url}/active", json={"is_active": False}).status_code == 200
    try:
        for login in ("teacher1", parent):
            for part in ("", "/attendance", "/results"):
                assert client_for(login).get(url + part).status_code == 404
        assert client_for("teacher1").get(f"{url}/risk").status_code == 404
        bell = client_for("teacher1").get("/api/early-bell").json()["students"]
        assert student not in [row["student_id"] for row in bell]
    finally:
        assert admin.put(f"{url}/active", json={"is_active": True}).status_code == 200


def test_children_are_linked_and_unlinked_at_once(admin, room, column, school_ids):
    children = column(
        "SELECT id FROM students WHERE school_id = %s ORDER BY id LIMIT 2", school_ids[A]
    )
    slip = add(admin, kind="parent", child_ids=children[:1])
    parent = own_password(slip)
    assert [row["id"] for row in parent.get("/api/students").json()] == children[:1]
    url = f"/api/users/{slip['id']}/children"
    assert admin.put(url, json={"student_ids": children[1:]}).status_code == 204
    assert [row["id"] for row in parent.get("/api/students").json()] == children[1:]


# Limits


def test_the_limit_stops_adding_and_bringing_back(admin, truth, school_ids, room):
    slip = add(admin)
    url = f"/api/users/{slip['id']}/active"
    assert admin.put(url, json={"is_active": False}).status_code == 200
    used = admin.get("/api/id-limits").json()["staff_used"]
    truth.execute("UPDATE schools SET staff_limit = %s WHERE id = %s", (used, school_ids[A]))
    for answer in (
        admin.post("/api/people", json={"kind": "teacher", "full_name": "Kiran Test"}),
        admin.put(url, json={"is_active": True}),
    ):
        assert answer.status_code == 409
        assert "All staff IDs of this school are used" in answer.json()["detail"]
    add(admin, kind="parent")  # parents have no limit
    assert admin.get("/api/id-limits").json()["staff_used"] == used


def test_the_limit_holds_when_many_are_added_at_the_same_moment(
    admin, truth, school_ids, room, class_id
):
    """Straight into the database as the API's role, without the lock that the API takes."""
    used = admin.get("/api/id-limits").json()["student_used"]
    truth.execute("UPDATE schools SET student_limit = %s WHERE id = %s", (used + 3, school_ids[A]))

    def one(number: int) -> bool:
        with Session(get_engine()) as db:
            set_school(db, school_ids[A])
            try:
                db.execute(
                    text(
                        "INSERT INTO students (school_id, class_id, admission_no, roll_no, "
                        "full_name, login_name) VALUES (:s, :c, :n, :r, 'Kiran Test', :n)"
                    ),
                    {"s": school_ids[A], "c": class_id, "n": f"race-{number}", "r": 800 + number},
                )
                db.commit()
            except IntegrityError as error:
                assert error.orig.diag.constraint_name == "students_id_limit"
                return False
            return True

    with ThreadPoolExecutor(10) as pool:
        added = list(pool.map(one, range(10)))
    assert sum(added) == 3
    assert admin.get("/api/id-limits").json()["student_used"] == used + 3


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE schools SET staff_limit = 9999",
        "UPDATE schools SET code = 'other'",
        "UPDATE users SET role = 'admin'",
        "UPDATE users SET is_fixed = false",
        "UPDATE users SET login_name = 'x'",
        "UPDATE changes SET what = 'x'",
        "DELETE FROM changes",
        "DELETE FROM classes",
        "DELETE FROM subjects",
    ],
)
def test_the_api_role_cannot_change_limits_roles_or_history(owner_engine, school_ids, change):
    with Session(get_engine()) as db:
        set_school(db, school_ids[A])
        with pytest.raises(ProgrammingError, match="permission denied"):
            db.execute(text(change))


# Many people from a file


def send(admin, kind, lines, save=False):
    answer = admin.post(
        "/api/people/import", json={"kind": kind, "text": "\n".join(lines), "save": save}
    )
    assert answer.status_code == 200, answer.text
    return answer.json()


GOOD = ["Name,Class,Roll number,Admission number", "Mira Test,9-A,,", "Dev Test,9 b,70,CSV-2"]


def test_a_good_file_is_shown_first_and_then_saved(admin, room, value):
    before = value("SELECT count(*) FROM students")
    number = value("SELECT next_login_no FROM schools WHERE code = 'neem'")
    shown = send(admin, "student", GOOD)
    assert [row["error"] for row in shown["rows"]] == [None, None]
    assert (shown["saved"], shown["slips"]) == (False, [])
    assert value("SELECT count(*) FROM students") == before
    assert value("SELECT next_login_no FROM schools WHERE code = 'neem'") == number
    saved = send(admin, "student", GOOD, save=True)
    assert saved["saved"] is True
    assert [slip["full_name"] for slip in saved["slips"]] == ["Mira Test", "Dev Test"]
    assert value("SELECT count(*) FROM students") == before + 2


def test_one_bad_line_means_that_nobody_is_saved(admin, room, value):
    lines = [
        *GOOD[:2],
        "=cmd(),9-A,,",
        "Ira Test,12-Z,,",
        "Ira Test,9-A,1,",
        "Ira Test,9-A,abc,",
        "Ira Test,9-A,91,SAME-1",
        "Ira Test,9-A,92,SAME-1",
        "Ira Test,9-A,93,X-1,more",
    ]
    before = value("SELECT count(*) FROM students")
    answer = send(admin, "student", lines, save=True)
    assert answer["saved"] is False
    assert answer["slips"] == []
    errors = [row["error"] for row in answer["rows"]]
    assert [at for at, error in enumerate(errors) if error is None] == [0, 5]
    assert errors[1].startswith("A name can have letters")
    assert errors[2] == "There is no class 12-Z"
    assert errors[3] == "This roll number is taken in the class"
    assert errors[6] == "Another student has this admission number"
    assert [row["line"] for row in answer["rows"]] == list(range(2, 10))
    assert value("SELECT count(*) FROM students") == before


def test_a_file_of_staff_and_parents(admin, room, value):
    taken = f"teacher1@{B}.example"
    file = ["name;email;level", "Ira Test;ira@file.example;Vice principal", f"Mira Test;{taken};"]
    answer = send(admin, "teacher", file)
    assert answer["rows"][0]["error"] is None
    assert "cannot be used" in answer["rows"][1]["error"]  # found already in the preview
    child = value("SELECT admission_no FROM students WHERE login_name LIKE 'neem-%%' LIMIT 1")
    other = value("SELECT admission_no FROM students WHERE login_name LIKE 'lotus-%%' LIMIT 1")
    lines = ["name,children", f"Ira Test,{child}", f"Mira Test,{other}"]
    errors = [row["error"] for row in send(admin, "parent", lines)["rows"]]
    assert errors == [None, f"No student has the admission number {other}"]
    saved = send(admin, "parent", lines[:2], save=True)["slips"][0]
    assert len(own_password(saved).get("/api/students").json()) == 1


@pytest.mark.parametrize(
    ("lines", "words"),
    [
        ([""], "Missing: name, class"),
        (["name,class"], "no people"),
        (["name,class,phone", "A B,9-A,1"], "Unknown column: phone"),
        (["name,class,name", "A B,9-A,1"], "twice"),
        (["name,class", *["Ira Test,9-A"] * 201], "200 people"),
        (["name,class", "Ren\ufffd,9-A"], "UTF-8"),
    ],
)
def test_a_file_that_cannot_be_used_is_explained(admin, lines, words):
    answer = send(admin, "student", lines, save=True)
    assert words in answer["problem"]
    assert answer["saved"] is False


def test_a_file_that_passes_the_limit_shows_where(admin, truth, school_ids, room):
    used = admin.get("/api/id-limits").json()["student_used"]
    truth.execute("UPDATE schools SET student_limit = %s WHERE id = %s", (used + 1, school_ids[A]))
    errors = [row["error"] for row in send(admin, "student", GOOD, save=True)["rows"]]
    assert errors[0] is None
    assert errors[1].startswith("All student IDs")


# History


def test_history_says_who_did_what_without_passwords_or_emails(admin, room, value):
    slip = add(admin, name="Farida Test", email="farida@history.example")
    new = admin.post(f"/api/users/{slip['id']}/password").json()
    lines = admin.get("/api/history", params={"kind": "people"}).json()
    assert lines[0]["what"] == "Gave Farida Test a new starting password"
    assert lines[1]["what"] == f"Added the teacher Farida Test ({slip['login_name']})"
    assert lines[0]["role"] == "admin"
    everything = value("SELECT string_agg(what, '|') FROM changes")
    for secret in (slip["starting_password"], new["starting_password"], "farida@"):
        assert secret not in everything
    older = admin.get("/api/history", params={"before": lines[0]["id"]}).json()
    assert older[0]["id"] < lines[0]["id"]
    assert admin.get("/api/history", params={"day": "2020-01-01"}).json() == []
