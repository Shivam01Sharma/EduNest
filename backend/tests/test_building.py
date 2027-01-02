"""A new school is built step by step: year, bell times, subjects, classes, logo."""

import io

import pytest
from PIL import Image

from tests.conftest import A, B


@pytest.fixture
def admin(client_for):
    return client_for("admin", B)


def settings(admin, **change):
    now = admin.get("/api/school/settings").json()
    now.pop("logo_version")
    return admin.put("/api/school/settings", json=now | change)


def test_classes_subjects_and_departments_are_added_and_changed(admin):
    before = admin.get("/api/setup").json()
    made = admin.post("/api/classes", json={"grade": 8, "section": "c"}).json()
    assert (made["section"], made["academic_year"]) == ("C", "2026-27")
    twice = admin.post("/api/classes", json={"grade": 8, "section": "C"})
    assert (twice.status_code, twice.json()["detail"]) == (409, "This class exists already")
    arts = admin.post("/api/departments", json={"name": "Arts"}).json()
    art = {"code": "art", "name": "Art", "department_id": arts["id"]}
    subject = admin.post("/api/subjects", json=art).json()
    assert subject["code"] == "ART"
    assert admin.post("/api/subjects", json=art).status_code == 409
    url = f"/api/subjects/{subject['id']}"
    changed = admin.patch(url, json=art | {"name": "Fine Art", "department_id": None}).json()
    assert (changed["name"], changed["department_id"]) == ("Fine Art", None)
    after = admin.get("/api/setup").json()
    assert after == before | {
        "classes": before["classes"] + 1,
        "subjects": before["subjects"] + 1,
    }
    for bad in ({"grade": 13, "section": "A"}, {"grade": 1, "section": "A B"}):
        assert admin.post("/api/classes", json=bad).status_code == 422


def test_bell_times_move_the_lessons_and_cannot_lose_them(admin):
    periods = admin.get("/api/school/settings").json()["periods"]
    place = admin.get("/api/classes").json()[-1]["id"]
    later = [dict(one) for one in periods]
    later[0]["starts_at"] = "07:50:00"
    assert settings(admin, periods=later).status_code == 200
    first = admin.get(f"/api/classes/{place}/timetable").json()[0]
    assert (first["period"], first["starts_at"]) == (1, "07:50:00")
    lost = settings(admin, periods=periods[:5])
    assert lost.status_code == 409
    assert lost.json()["detail"].startswith("Period 6 has 20 lessons")
    for bad in (
        [periods[1]],
        [periods[0] | {"ends_at": "07:00"}],
        [periods[0], periods[1] | {"starts_at": "08:10"}],
    ):
        assert settings(admin, periods=bad).status_code == 422
    assert settings(admin, periods=periods).status_code == 200


def test_the_school_year_takes_all_classes_with_it(admin, column, school_ids):
    assert settings(admin, academic_year="2027-29").status_code == 422
    assert settings(admin, academic_year="2027-28").status_code == 200
    years = "SELECT DISTINCT academic_year FROM classes WHERE school_id = %s"
    assert column(years, school_ids[B]) == ["2027-28"]
    assert column(years, school_ids[A]) == ["2026-27"]
    assert settings(admin, academic_year="2026-27").status_code == 200


def test_saturday_can_be_added_but_not_taken_away_with_lessons(admin):
    place = admin.get("/api/classes").json()[-1]["id"]
    row = admin.get(f"/api/classes/{place}/teachers").json()["subjects"][0]
    lesson = {"subject_id": row["subject_id"], "teacher_id": row["teacher_id"]}
    url = f"/api/classes/{place}/timetable/6/1"
    assert admin.put(url, json=lesson).status_code == 422
    assert settings(admin, week_days=6).status_code == 200
    assert admin.put(url, json=lesson).status_code == 204
    assert "Saturday" in settings(admin, week_days=5).json()["detail"]
    assert admin.delete(url).status_code == 204
    assert settings(admin, week_days=5).status_code == 200


def picture(kind="PNG", size=(600, 300), **options):
    out = io.BytesIO()
    Image.new("RGB", size, "#1f7562").save(out, kind, **options)
    return out.getvalue()


def send(admin, content, name="logo.png", kind="image/png"):
    return admin.post("/api/school/logo", files={"file": (name, content, kind)})


def test_a_logo_is_drawn_again_and_seen_only_in_its_school(admin, client_for):
    exif = Image.Exif()
    exif[0x010E] = "secret place"
    for kind in ("PNG", "JPEG", "WEBP"):
        content = picture(kind, exif=exif) + b"<script>alert(1)</script>"
        assert send(admin, content).status_code == 204, kind
        answer = client_for("parent1", B).get("/api/school/logo")
        assert answer.headers["content-type"] == "image/png"
        assert answer.headers["x-content-type-options"] == "nosniff"
        assert b"script" not in answer.content
        assert b"secret" not in answer.content
        assert Image.open(io.BytesIO(answer.content)).size == (256, 128)
    assert admin.get("/api/school").json()["logo_version"] == 3
    assert client_for("admin", A).get("/api/school/logo").status_code == 404
    assert client_for("teacher1", B).delete("/api/school/logo").status_code == 403
    assert admin.delete("/api/school/logo").status_code == 204
    assert admin.get("/api/school/logo").status_code == 404


@pytest.mark.parametrize(
    "content",
    [
        b"",
        b"<svg xmlns='http://www.w3.org/2000/svg'><script>alert(1)</script></svg>",
        b"\x89PNG\r\n\x1a\n" + b"0" * 50,
        picture("GIF"),
        picture("BMP"),
        picture()[:60],
        picture(size=(10, 10)),
        picture(size=(4100, 40)),
        picture() + b"0" * 1024 * 1024,
    ],
    ids=["empty", "svg", "broken", "gif", "bmp", "cut", "tiny", "huge", "heavy"],
)
def test_other_files_are_not_a_logo(admin, content):
    assert send(admin, content).status_code == 422
    assert admin.get("/api/school").json()["logo_version"] == 0
