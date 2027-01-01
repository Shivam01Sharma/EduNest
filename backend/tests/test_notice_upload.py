"""Uploading text and PDF notices, and replacing an older notice."""

import pytest

from app.rag.documents import MAX_BYTES, read_document
from tests.conftest import A, B

FORM = {"title": "Kite day", "audience": "all"}


def pdf(*lines: str) -> bytes:
    """The smallest useful PDF: one page with these lines of text."""
    shown = " ".join(f"({line}) Tj 0 -14 Td" for line in lines)
    stream = f"BT /F1 12 Tf 50 700 Td {shown} ET".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Contents 4 0 R "
        b"/Resources << /Font << /F1 5 0 R >> >> >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(stream), stream),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    data, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(data))
        data += b"%d 0 obj\n%s\nendobj\n" % (number, body)
    table = b"".join(b"%010d 00000 n \n" % offset for offset in offsets)
    return data + (
        b"xref\n0 6\n0000000000 65535 f \n%strailer\n<< /Size 6 /Root 1 0 R >>\n"
        b"startxref\n%d\n%%%%EOF" % (table, len(data))
    )


def upload(client, name, data, **form):
    return client.post("/api/notices/upload", data=FORM | form, files={"file": (name, data)})


@pytest.mark.parametrize(
    ("name", "data"),
    [
        ("kite.txt", b"Kite day is on 14 January 2027.\nBring your own kite."),
        ("KITE.PDF", pdf("Kite day is on 14", "January 2027. Bring your own kite.")),
    ],
)
def test_uploaded_notice_is_readable_and_searchable(client_for, value, name, data):
    admin = client_for("admin")
    response = upload(admin, name, data)
    assert response.status_code == 201, response.text
    notice = response.json()
    assert notice["body"] == "Kite day is on 14 January 2027. Bring your own kite."
    parts = "SELECT count(*) FROM notice_chunks WHERE notice_id = %s"
    assert value(parts, notice["id"]) == 1
    assert client_for("parent1").get(f"/api/notices/{notice['id']}").status_code == 200
    assert admin.delete(f"/api/notices/{notice['id']}").status_code == 204
    assert value(parts, notice["id"]) == 0


@pytest.mark.parametrize(
    ("name", "data", "message"),
    [
        ("a.docx", b"text", "Only .txt and .pdf"),
        ("a.pdf", b"not a pdf", "not a PDF"),
        ("a.pdf", b"%PDF-1.4 broken", "could not be read"),
        ("a.pdf", pdf(), "scanned"),
        ("a.txt", b"\xff\xfe\x00", "UTF-8"),
        ("a.txt", b"  \n ", "No text"),
        ("a.txt", b"x" * 20_001, "longer"),
        ("a.txt", b"x" * (MAX_BYTES + 1), "2 MB"),
    ],
)
def test_bad_files_are_refused_with_a_reason(client_for, name, data, message):
    response = upload(client_for("admin"), name, data)
    assert response.status_code == 422
    assert message in response.json()["detail"]


def test_only_admins_upload(client_for):
    for login in ("teacher1", "parent1"):
        assert upload(client_for(login), "a.txt", b"Hello there.").status_code == 403


def test_null_characters_are_removed(client_for):
    assert read_document("a.txt", b"a\x00b") == "ab"
    admin = client_for("admin")
    body = {"title": "T\x00itle", "body": "B\x00ody", "audience": "all"}
    notice = admin.post("/api/notices", json=body).json()
    assert (notice["title"], notice["body"]) == ("Title", "Body")
    admin.delete(f"/api/notices/{notice['id']}")


def test_replacing_a_notice(client_for, value):
    admin = client_for("admin")
    old = upload(admin, "a.txt", b"Kite day is on 14 January 2027.").json()["id"]
    assert (
        upload(admin, "b.txt", b"Kite day is off.", replaces_id=old, audience="parents").status_code
        == 422
    )
    new = upload(admin, "b.txt", b"Kite day is on 15 January 2027.", replaces_id=old).json()
    assert new["replaces_id"] == old
    assert upload(admin, "c.txt", b"Kite day again.", replaces_id=old).status_code == 409
    # Without the newer notice, the older one counts again; deleting the old one keeps the new.
    assert admin.delete(f"/api/notices/{old}").status_code == 204
    assert admin.get(f"/api/notices/{new['id']}").json()["replaces_id"] is None
    assert admin.delete(f"/api/notices/{new['id']}").status_code == 204


def test_cannot_replace_the_other_schools_notice(client_for, value, school_ids):
    other = value(
        """SELECT max(n.id) FROM notices n WHERE school_id = %s AND audience = 'all'
           AND NOT EXISTS (SELECT 1 FROM notices x WHERE x.replaces_id = n.id)""",
        school_ids[B],
    )
    response = upload(client_for("admin", A), "a.txt", b"We replace yours.", replaces_id=other)
    assert response.status_code == 404


def status_of(client, notice_id: int) -> dict:
    rows = {row["notice_id"]: row for row in client.get("/api/notices/index").json()}
    return rows[notice_id]


def test_index_status(client_for, value, column, school_ids):
    admin = client_for("admin")
    rows = admin.get("/api/notices/index").json()
    own = column("SELECT id FROM notices WHERE school_id = %s", school_ids[A])
    assert sorted(row["notice_id"] for row in rows) == sorted(own)
    assert all(row["parts"] > 0 for row in rows)
    for login in ("teacher1", "parent1"):
        assert client_for(login).get("/api/notices/index").status_code == 403

    old = admin.post("/api/notices/upload", data=FORM, files={"file": ("a.txt", b"Kites at 4.")})
    old_id = old.json()["id"]
    assert status_of(admin, old_id) == {"notice_id": old_id, "parts": 1, "replaced_by": None}
    form = FORM | {"replaces_id": old_id}
    new = admin.post("/api/notices/upload", data=form, files={"file": ("b.txt", b"Kites at 5.")})
    new_id = new.json()["id"]
    assert status_of(admin, old_id)["replaced_by"] == new_id
    assert admin.delete(f"/api/notices/{new_id}").status_code == 204
    assert status_of(admin, old_id)["replaced_by"] is None
    assert admin.delete(f"/api/notices/{old_id}").status_code == 204
    assert value("SELECT count(*) FROM notice_chunks WHERE notice_id = %s", old_id) == 0
