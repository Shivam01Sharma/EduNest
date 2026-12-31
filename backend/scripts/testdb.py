"""Build a test database: roles, all migrations, demo data."""

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine

from app.config import ROOT, get_settings
from app.seed import seed
from scripts.bootstrap import bootstrap

PASSWORD = "demo-password-for-tests"  # noqa: S105 - only for throwaway databases


def build(database: str) -> None:
    if "_test" not in database:
        raise RuntimeError("Test database names must contain '_test': they are dropped on each run")
    settings = get_settings()
    bootstrap(settings, database, recreate=True)
    config = Config(
        ROOT / "backend" / "alembic.ini", attributes={"quiet": True, "database": database}
    )
    command.upgrade(config, "head")
    engine = create_engine(settings.owner_url(database))
    seed(engine, PASSWORD)
    engine.dispose()
