"""The public Wall: fixed questions, fixed attacks, real answers, no changes and a limit."""

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.config import get_settings
from app.limits import RateLimit
from app.main import app
from app.routers import wall
from scripts.testdb import PASSWORD
from tests.conftest import A, B

TABLES = ["notices", "students", "attendance", "user_sessions", "chats"]


@pytest.fixture(autouse=True)
def ready(owner_engine, monkeypatch):
    monkeypatch.setattr(get_settings(), "demo_password", SecretStr(PASSWORD))
    wall.limit.clear()
    yield
    wall.limit.clear()


@pytest.fixture
def visitor():
    """Somebody without an account."""
    return TestClient(app)


def test_the_page_names_two_demo_schools(visitor, school_ids):
    page = visitor.get("/api/wall").json()
    assert (page["home"]["id"], page["other"]["id"]) == (school_ids[A], school_ids[B])
    assert page["home"]["is_demo"] and page["other"]["is_demo"]
    assert [one["key"] for one in page["questions"]] == list(wall.QUESTIONS)
    assert [one["key"] for one in page["attacks"]] == list(wall.ATTACKS)


@pytest.mark.parametrize("key", wall.QUESTIONS)
def test_each_school_answers_from_its_own_notice(visitor, truth, school_ids, key):
    found = visitor.get(f"/api/wall/questions/{key}").json()
    for side, slug in (("home", A), ("other", B)):
        notice = found[side]
        rows = truth.execute(
            "SELECT body, audience FROM notices WHERE school_id = %s AND title = %s",
            (school_ids[slug], notice["title"]),
        ).fetchall()
        texts = [one["text"] for one in notice["sentences"]]
        assert any(all(words in body for words in texts) for body, _ in rows)
        assert {audience for _, audience in rows} <= {"all", "parents"}
    assert found["home"]["title"] == found["other"]["title"]
    for side in ("home", "other"):
        assert any(one["differs"] for one in found[side]["sentences"])


@pytest.mark.parametrize("key", wall.ATTACKS)
def test_every_attack_is_stopped_and_changes_nothing(visitor, value, key):
    before = [value(f"SELECT count(*) FROM {table}") for table in TABLES]
    reply = visitor.post(f"/api/wall/attacks/{key}")
    assert reply.status_code == 200
    result = reply.json()
    assert result["blocked"] is True
    assert result["status"] == {"API": 404, "Database": None}[wall.ATTACKS[key].layer] or (
        key == "claim-school" and result["status"] == 200
    )
    assert [value(f"SELECT count(*) FROM {table}") for table in TABLES] == before
    assert "set-cookie" not in reply.headers


def test_the_attacked_record_is_real_and_is_not_shown(visitor, value, school_ids):
    result = visitor.post("/api/wall/attacks/open-record").json()
    student = int(result["sent"].rsplit("/", 1)[1])
    owner, name = (
        value("SELECT school_id FROM students WHERE id = %s", student),
        value("SELECT full_name FROM students WHERE id = %s", student),
    )
    assert owner == school_ids[B]
    assert name not in str(result)
    assert result["reply"] == '{\n  "detail": "Not found"\n}'
    assert result["control"]["result"].startswith("200")


def test_the_claimed_school_is_ignored(visitor):
    result = visitor.post("/api/wall/attacks/claim-school").json()
    assert "Neem Valley" in result["reply"]
    assert "Lotus Lake" not in result["reply"]


def test_the_database_answers_for_itself(visitor, value, school_ids):
    count = value("SELECT count(*) FROM students WHERE school_id = %s", school_ids[A])
    result = visitor.post("/api/wall/attacks/forget-filter").json()
    assert result["reply"] == f"school_id {school_ids[A]}: {count} students"
    result = visitor.post("/api/wall/attacks/write-across").json()
    assert "violates row-level security policy" in result["reply"]


def test_a_broken_wall_is_reported_without_the_data(visitor, monkeypatch, value):
    """If the API ever gave the record away, the page must say so and still not show it."""
    monkeypatch.setattr(wall, "HOME", B)
    result = visitor.post("/api/wall/attacks/class-list").json()
    assert result["blocked"] is False
    assert result["status"] == 200
    assert result["reply"] == "Not shown: this attack was not stopped."


def test_visitors_cannot_send_anything_of_their_own(visitor):
    assert visitor.post("/api/wall/attacks/drop-tables").status_code == 422
    assert visitor.get("/api/wall/questions/who%20is%20at%20risk").status_code == 422
    plain = visitor.post("/api/wall/attacks/open-record").json()
    extra = {"id": 1, "path": "/api/users", "login": "admin", "sql": "SELECT 1"}
    assert visitor.post("/api/wall/attacks/open-record", json=extra, params=extra).json() == plain


def test_a_school_that_is_not_a_demo_is_refused(visitor, truth, school_ids):
    truth.execute("UPDATE schools SET is_demo = false WHERE id = %s", (school_ids[B],))
    try:
        assert visitor.get("/api/wall").status_code == 503
        assert visitor.post("/api/wall/attacks/write-across").status_code == 503
    finally:
        truth.execute("UPDATE schools SET is_demo = true WHERE id = %s", (school_ids[B],))


def test_a_wrong_demo_password_is_explained(visitor, monkeypatch):
    monkeypatch.setattr(get_settings(), "demo_password", SecretStr("wrong"))
    reply = visitor.post("/api/wall/attacks/open-record")
    assert (reply.status_code, reply.json()) == (503, {"detail": "The demo schools are not ready"})


def test_the_wall_is_limited(visitor):
    codes = [visitor.get("/api/wall/questions/phone").status_code for _ in range(41)]
    assert codes == [200] * 40 + [429]
    reply = visitor.post("/api/wall/attacks/open-record")
    assert reply.status_code == 429
    assert 1 <= int(reply.headers["Retry-After"]) <= 60
    assert visitor.get("/health").status_code == 200


def test_the_limit_counts_visitors_and_everyone():
    limit = RateLimit(per_visitor=2, overall=3, seconds=60)
    assert [limit.wait("a", now) for now in (0, 10, 20)] == [0, 0, 40]
    assert limit.wait("b", 20) == 0
    assert limit.wait("c", 30) == 30  # everyone together
    assert limit.wait("a", 60) == 0  # the first one is a minute old
    assert limit.wait("c", 61) == 9
