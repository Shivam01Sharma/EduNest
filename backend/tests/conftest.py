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

from app.main import app
from app.rag.embedding import get_embedder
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
