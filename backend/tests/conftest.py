"""Tests run on real PostgreSQL in their own database, never the development one."""

import os

from app.config import get_settings

TEST_DATABASE = get_settings().pg_test_database
if "_test" not in TEST_DATABASE:
    raise RuntimeError("PG_TEST_DATABASE must contain '_test': it is dropped on every run")
os.environ["PG_DATABASE"] = TEST_DATABASE
os.environ["EDUNEST_ENV"] = "test"
get_settings.cache_clear()

import psycopg
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.agent.graph import answer
from app.agent.tools import Context
from app.db import get_engine, set_school
from app.main import app
from app.models import Role
from app.rag.embedding import get_embedder
from app.security import Identity
from scripts.agent_cases import TODAY
from scripts.bootstrap import bootstrap
from scripts.testdb import PASSWORD, WordEmbeddings, build

A, B = "neem-valley", "lotus-lake"
app.dependency_overrides[get_embedder] = WordEmbeddings


@pytest.fixture(scope="session")
def owner_engine():
    settings = get_settings()
    template = os.environ.get("PG_TEST_TEMPLATE")  # set by scripts.check to save time
    if template:
        bootstrap(settings, TEST_DATABASE, recreate=True, template=template)
    else:
        build(TEST_DATABASE)
    engine = create_engine(settings.owner_url())
    yield engine
    engine.dispose()


@pytest.fixture(scope="session")
def truth(owner_engine):
    """Superuser connection: sees every school, used only to know the right answer."""
    settings = get_settings()
    with psycopg.connect(
        host=settings.pg_host,
        port=settings.pg_port,
        dbname=TEST_DATABASE,
        user=settings.pg_superuser,
        password=settings.pg_superuser_password.get_secret_value(),
        autocommit=True,
    ) as conn:
        yield conn


@pytest.fixture(scope="session")
def value(truth):
    """First column of the first row."""
    return lambda query, *args: truth.execute(query, args).fetchone()[0]


@pytest.fixture(scope="session")
def column(truth):
    """First column of every row."""
    return lambda query, *args: [row[0] for row in truth.execute(query, args)]


@pytest.fixture(scope="session")
def school_ids(value):
    return {slug: value("SELECT id FROM schools WHERE slug = %s", slug) for slug in (A, B)}


@pytest.fixture(scope="session")
def client_for(owner_engine):
    """Logged-in client for an account, e.g. client_for("teacher1"). Logs in once."""
    clients: dict[str, TestClient] = {}

    def get(login: str, school: str = A) -> TestClient:
        email = f"{login}@{school}.example"
        if email not in clients:
            client = TestClient(app)
            response = client.post("/api/auth/login", json={"email": email, "password": PASSWORD})
            assert response.status_code == 200, response.text
            clients[email] = client
        return clients[email]

    return get


@pytest.fixture
def ask(owner_engine, truth):
    """Ask the agent as one account, with a fake model."""
    from tests.agent_fakes import Fake

    def run(login, planned, written=None, *, school=A, question="?", history=None):
        email = f"{login}@{school}.example"
        query = "SELECT id, school_id, role FROM users WHERE email = %s"
        user_id, school_id, role = truth.execute(query, (email,)).fetchone()
        user = Identity(user_id, school_id, Role(role), login, email)
        fake = Fake(planned, written)
        with Session(get_engine()) as db:
            set_school(db, school_id)
            ctx = Context(db, user, WordEmbeddings(), TODAY)
            events = list(answer(ctx, fake.models, question, history))
        done = events[-1]
        assert done.kind == "finish"
        assert "".join(e.data["text"] for e in events if e.kind == "answer") == done.data["answer"]
        return done.data | {"events": [e.kind for e in events], "seen": fake.seen}

    return run
