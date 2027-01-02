import hashlib
import re

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.security import COOKIE
from tests.conftest import PASSWORD, A

EMAIL = f"parent1@{A}.example"


@pytest.fixture
def client(owner_engine):
    return TestClient(app)


def log_in(client, email=EMAIL, password=PASSWORD):
    return client.post("/api/auth/login", json={"email": email, "password": password})


def test_login_returns_identity_and_safe_cookie(client):
    response = log_in(client)
    assert response.status_code == 200
    assert response.json()["role"] == "parent"
    assert response.json()["must_change_password"] is False
    assert PASSWORD not in response.text
    assert "hash" not in response.text
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert client.get("/api/auth/me").json()["email"] == EMAIL


def test_cookie_is_secure_when_configured(client, monkeypatch):
    from app.config import get_settings

    monkeypatch.setattr(get_settings(), "cookie_secure", True)
    assert "secure" in log_in(client).headers["set-cookie"].lower()


def test_email_is_not_case_sensitive(client):
    assert log_in(client, EMAIL.upper()).status_code == 200


def test_wrong_password_and_unknown_email_look_the_same(client):
    wrong = log_in(client, password="wrong")
    unknown = log_in(client, email="nobody@nowhere.example")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()
    assert "set-cookie" not in wrong.headers


def test_password_is_stored_as_argon2(value):
    stored = value("SELECT password_hash FROM users WHERE email = %s", EMAIL)
    assert stored.startswith("$argon2id$")


def test_only_a_hash_of_the_session_token_is_stored(client, value):
    log_in(client)
    token = client.cookies[COOKIE]
    count = "SELECT count(*) FROM user_sessions WHERE token_hash = %s"
    assert value(count, token) == 0
    assert value(count, hashlib.sha256(token.encode()).hexdigest()) == 1


def test_logout_ends_the_session_on_the_server(client):
    log_in(client)
    token = client.cookies[COOKIE]
    assert client.post("/api/auth/logout").status_code == 204
    replay = TestClient(app, cookies={COOKIE: token})
    assert replay.get("/api/auth/me").status_code == 401


def test_expired_session_is_refused(client, truth):
    log_in(client)
    token_hash = hashlib.sha256(client.cookies[COOKIE].encode()).hexdigest()
    truth.execute(
        "UPDATE user_sessions SET expires_at = now() - interval '1 second' WHERE token_hash = %s",
        (token_hash,),
    )
    assert client.get("/api/auth/me").status_code == 401


def test_made_up_token_is_refused(owner_engine):
    assert TestClient(app, cookies={COOKIE: "x"}).get("/api/auth/me").status_code == 401


def test_deactivated_user_is_locked_out_at_once(client, truth):
    email = f"parent2@{A}.example"
    assert log_in(client, email).status_code == 200
    truth.execute("UPDATE users SET is_active = false WHERE email = %s", (email,))
    try:
        assert client.get("/api/auth/me").status_code == 401
        assert log_in(client, email).status_code == 401
    finally:
        truth.execute("UPDATE users SET is_active = true WHERE email = %s", (email,))


# A new public address must be added here on purpose.
PUBLIC = {
    "/api/auth/login",
    "/health",
    "/api/wall",
    "/api/wall/questions/{key}",
    "/api/wall/attacks/{key}",
}


def test_every_endpoint_except_the_public_ones_needs_a_login(client):
    checked = 0
    for path, methods in app.openapi()["paths"].items():
        if path in PUBLIC:
            continue
        url = re.sub(r"{\w+}", "1", path)
        for method in methods:
            assert client.request(method, url).status_code == 401, f"{method} {path}"
            checked += 1
    assert checked >= 50


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
