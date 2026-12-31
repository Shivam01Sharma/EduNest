"""Build a test database: roles, all migrations, demo data."""

import math
import re
import zlib

from alembic import command
from alembic.config import Config
from langchain_core.embeddings import Embeddings
from sqlalchemy import create_engine

from app.config import ROOT, get_settings
from app.seed import seed
from scripts.bootstrap import bootstrap

PASSWORD = "demo-password-for-tests"  # noqa: S105 - only for throwaway databases


class WordEmbeddings(Embeddings):
    """Counts words instead of using a model: quick and repeatable. test_rag_models.py uses the
    real models."""

    def embed_query(self, text: str) -> list[float]:
        vector = [0.0] * 384
        for word in re.findall(r"\w+", text.lower()):
            vector[zlib.crc32(word.encode()) % 384] += 1
        length = math.hypot(*vector) or 1
        return [value / length for value in vector]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_query(text) for text in texts]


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
    seed(engine, PASSWORD, embedder=WordEmbeddings())
    engine.dispose()
