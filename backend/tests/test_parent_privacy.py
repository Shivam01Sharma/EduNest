"""Nothing a parent can receive says anything about risk: every GET route and the assistant."""

import json

import pytest

from app.main import app
from app.routers.assistant import models
from tests.agent_fakes import Fake, draft, need, plan

STAFF = {
    "/api/users",
    "/api/parent-links",
    "/api/teacher-assignments",
    "/api/early-bell",
    "/api/attendance/last-day",
    "/api/notices/index",
    "/api/classes/{class_id}/students",
    "/api/classes/{class_id}/attendance",
    "/api/classes/{class_id}/risk",
    "/api/students/{student_id}/risk",
    "/api/classes/{class_id}/teachers",
    "/api/departments",
    "/api/history",
    "/api/id-limits",
    "/api/people/students",
    "/api/school/settings",
    "/api/setup",
    "/api/substitutions",
    "/api/timetable",
}
MISSING = {"/api/chats/{chat_id}", "/api/school/logo"}  # no such chat, and no logo yet
HIDDEN = {"risk", "score", "flagged", "signals", "reasons", "model_version", "direction"}


def keys(data) -> set[str]:
    if isinstance(data, dict):
        return set(data) | {key for value in data.values() for key in keys(value)}
    return {key for item in data for key in keys(item)} if isinstance(data, list) else set()


def get_routes() -> list[str]:
    paths = app.openapi()["paths"]
    return [path for path, methods in paths.items() if "get" in methods and "/api/" in path]


def test_no_route_gives_a_parent_risk_information(client_for):
    parent = client_for("parent1")
    child = parent.get("/api/students").json()[0]
    values = {
        "student_id": child["id"],
        "class_id": child["class_id"],
        "notice_id": parent.get("/api/notices").json()[0]["id"],
        "chat_id": 0,
        "key": "attendance",  # the public Wall
    }
    routes = get_routes()
    assert set(routes) >= STAFF
    for path in routes:
        response = parent.get(path.format(**values), params={"day": "2026-12-14"})
        if path in STAFF:
            assert response.status_code == 403, path
            assert response.json() == {"detail": "Your role cannot do this"}
            continue
        assert response.status_code == (404 if path in MISSING else 200), path
        if path in MISSING:
            continue
        assert not keys(response.json()) & HIDDEN, path
        assert "risk" not in response.text.lower(), path


@pytest.mark.parametrize("tool", ["student_risk", "class_risk"])
def test_the_assistant_gives_a_parent_no_risk(client_for, tool):
    fake = Fake(plan(need(tool, student="Naina")), draft("The risk is 0.9.", notices=False))
    app.dependency_overrides[models] = lambda: fake.models
    try:
        reply = client_for("parent1").post("/api/assistant", json={"question": "Will Naina fail?"})
    finally:
        app.dependency_overrides.pop(models)
    assert reply.status_code == 200
    assert "risk" not in reply.text.lower()
    events = [json.loads(line[6:]) for line in reply.text.splitlines() if line.startswith("data: ")]
    assert not {key for event in events for key in keys(event)} & HIDDEN
    assert events[0] == {"routes": ["refuse"]}
    assert len(fake.seen) == 1  # refused before any lookup
