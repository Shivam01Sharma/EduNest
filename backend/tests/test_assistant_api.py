"""The assistant through the API: events, saved chats and failures."""

import json

import pytest

from app.main import app
from app.routers.assistant import models
from tests.agent_fakes import Fake, draft, need, plan
from tests.conftest import B


@pytest.fixture
def say():
    """Set the fake model for the API."""

    def use(planned, written=None):
        fake = Fake(planned, written)
        app.dependency_overrides[models] = lambda: fake.models
        return fake

    yield use
    app.dependency_overrides.pop(models, None)


def stream(client, question="How is Dev?", **more):
    response = client.post("/api/assistant", json={"question": question, **more})
    assert response.status_code == 200, response.text
    blocks = [block.split("\n", 1) for block in response.text.strip().split("\n\n")]
    return [(kind[7:], json.loads(data[6:])) for kind, data in blocks]


ATTENDANCE = plan(need("attendance", student="Dev"))
SAID = draft("Dev was there 92.1% of the time. Dev was absent 9 days.", notices=False)


def test_events_and_memory(client_for, say):
    client = client_for("parent2")
    say(ATTENDANCE, SAID)
    events = stream(client)
    kinds = [kind for kind, _ in events]
    assert kinds == ["route", "tool", "answer", "answer", "sources", "finish"]
    assert events[1][1]["result"]["days_absent"] == 9  # the raw record, shown beside the answer
    chat_id = events[-1][1]["chat_id"]
    fake = say(ATTENDANCE, SAID)
    assert stream(client, "And last month?", chat_id=chat_id)[-1][1]["chat_id"] == chat_id
    assert "How is Dev?" in fake.seen[0]
    assert "Dev Thakur" in fake.seen[0]
    assert "92.1" not in fake.seen[0]  # earlier answers are not given to the model
    rows = client.get(f"/api/chats/{chat_id}").json()
    assert [row["question"] for row in rows] == ["How is Dev?", "And last month?"]


def test_memory_is_short(client_for, say):
    client, chat_id = client_for("parent2"), None
    for number in range(5):
        fake = say(ATTENDANCE, SAID)
        more = {"chat_id": chat_id} if chat_id else {}
        chat_id = stream(client, f"question {number}", **more)[-1][1]["chat_id"]
    history = fake.seen[0].split("Earlier messages (JSON):")[1]
    assert "question 0" not in history
    assert "question 1" in history


def test_chats_belong_to_one_user(client_for, say, value):
    say(ATTENDANCE, SAID)
    chat_id = stream(client_for("parent2"))[-1][1]["chat_id"]
    for client in (client_for("parent3"), client_for("admin"), client_for("admin", B)):
        assert client.get(f"/api/chats/{chat_id}").status_code == 404
        assert client.delete(f"/api/chats/{chat_id}").status_code == 404
        body = {"question": "And now?", "chat_id": chat_id}
        assert client.post("/api/assistant", json=body).status_code == 404
        assert chat_id not in [chat["id"] for chat in client.get("/api/chats").json()]
        assert client.delete("/api/chats").status_code == 204
    assert value("SELECT count(*) FROM chat_messages WHERE chat_id = %s", chat_id) == 1


def test_users_can_delete_their_chats(client_for, say, value):
    client = client_for("parent4")
    say(plan(need("attendance")), draft("Fine.", notices=False))
    first, second = (stream(client)[-1][1]["chat_id"] for _ in range(2))
    assert client.delete(f"/api/chats/{first}").status_code == 204
    assert value("SELECT count(*) FROM chat_messages WHERE chat_id = %s", first) == 0
    assert [chat["id"] for chat in client.get("/api/chats").json()] == [second]
    assert client.delete("/api/chats").status_code == 204
    assert client.get("/api/chats").json() == []


def test_provider_failure_gives_a_clear_message_and_saves_nothing(client_for, say):
    client = client_for("parent5")
    say(RuntimeError("503 UNAVAILABLE key=secret"))
    events = stream(client)
    assert [kind for kind, _ in events] == ["error"]
    assert "try again" in events[0][1]["message"]
    assert "secret" not in json.dumps(events)
    assert client.get("/api/chats").json() == []


def test_the_endpoint_needs_a_login_and_refuses_extra_fields(client_for, say):
    from fastapi.testclient import TestClient

    say(ATTENDANCE, SAID)
    assert TestClient(app).post("/api/assistant", json={"question": "Hi"}).status_code == 401
    for extra in ({"school_id": 2}, {"role": "admin"}, {"user_id": 1}):
        body = {"question": "Hi", **extra}
        assert client_for("parent2").post("/api/assistant", json=body).status_code == 422
