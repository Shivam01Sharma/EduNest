"""Database access for the API.

The API role cannot bypass row-level security. Policies compare school_id with the
setting app.school_id, which lasts for one transaction only. If it is missing, no rows match.
"""

from collections.abc import Iterator
from contextlib import contextmanager
from functools import lru_cache

from sqlalchemy import Engine, create_engine, event, text
from sqlalchemy.orm import Session

from app.config import get_settings

SET_LOCAL = text("SELECT set_config(:name, :value, true)")


@lru_cache
def get_engine() -> Engine:
    return create_engine(get_settings().app_url(), pool_pre_ping=True, hide_parameters=True)


def get_db() -> Iterator[Session]:
    with Session(get_engine()) as db:
        yield db


@event.listens_for(Session, "after_begin")
def _apply_school(session: Session, _transaction, connection) -> None:
    school_id = session.info.get("school_id")
    if school_id is not None:
        connection.execute(SET_LOCAL, {"name": "app.school_id", "value": str(school_id)})


def set_school(db: Session, school_id: int) -> None:
    """Limit this session, including any later transactions, to one school."""
    db.info["school_id"] = school_id
    db.execute(SET_LOCAL, {"name": "app.school_id", "value": str(school_id)})


@contextmanager
def lookup(db: Session, name: str, value: str) -> Iterator[None]:
    """Login happens before the school is known. Policies let the API read only the one
    row whose email or session hash it already holds; the key is cleared straight after."""
    db.execute(SET_LOCAL, {"name": name, "value": value})
    try:
        yield
    finally:
        db.execute(SET_LOCAL, {"name": name, "value": ""})
