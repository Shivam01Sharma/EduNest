"""Find the notice parts that may answer a question.

Every query starts from scope.current_notices: own school, own audience, not replaced. Row-level
security repeats the school limit inside PostgreSQL.

Vector search is exact. An approximate index (HNSW) picks its neighbours from all schools first and
drops the other schools' rows afterwards, so a user could get too few results. A school has a few
hundred parts, so comparing all of them takes milliseconds. MATERIALIZED makes PostgreSQL work out
the school's own rows first, even if someone adds such an index later.
"""

import datetime as dt
from dataclasses import dataclass
from typing import Literal

from langchain_core.callbacks import CallbackManagerForRetrieverRun
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.retrievers import BaseRetriever
from sqlalchemy import Select, func, select
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.orm import Session

from app import scope
from app.models import NoticeChunk
from app.rag.embedding import Reranker
from app.security import Identity

Mode = Literal["meaning", "keyword", "hybrid", "hybrid_rerank"]
CANDIDATES = 20  # parts taken from each kind of search
NOTICES = 5  # notices given to the answer model
RRF_K = 60  # usual constant for reciprocal rank fusion


@dataclass(frozen=True)
class Hit:
    """One notice with its matching parts, best part first."""

    notice_id: int
    title: str
    published_on: dt.date
    body: str
    parts: tuple[str, ...]


def _own_parts(user: Identity, *extra) -> Select:
    current = scope.current_notices(user).subquery()
    return select(NoticeChunk.id, *extra).join(
        current,
        (current.c.id == NoticeChunk.notice_id) & (current.c.school_id == NoticeChunk.school_id),
    )


def by_meaning(db: Session, user: Identity, vector: list[float]) -> list[int]:
    distance = NoticeChunk.embedding.cosine_distance(vector).label("distance")
    own = _own_parts(user, distance).cte("own").prefix_with("MATERIALIZED")
    return list(db.scalars(select(own.c.id).order_by(own.c.distance, own.c.id).limit(CANDIDATES)))


def by_keywords(db: Session, user: Identity, question: str) -> list[int]:
    # plainto_tsquery cleans the text and joins words with AND; a question needs OR.
    every = func.plainto_tsquery("english", question).cast(TSQUERY)
    any_word = func.replace(func.cast(every, type_=NoticeChunk.content.type), "&", "|")
    query = any_word.cast(TSQUERY)
    rank = func.ts_rank(NoticeChunk.words, query, 1)
    return list(
        db.scalars(
            _own_parts(user)
            .where(NoticeChunk.words.op("@@")(query))
            .order_by(rank.desc(), NoticeChunk.id)
            .limit(CANDIDATES)
        )
    )


def fuse(*rankings: list[int]) -> list[int]:
    """Reciprocal rank fusion: a part that is high in either list comes out high."""
    scores: dict[int, float] = {}
    for ranking in rankings:
        for place, chunk_id in enumerate(ranking, 1):
            scores[chunk_id] = scores.get(chunk_id, 0) + 1 / (RRF_K + place)
    return sorted(scores, key=lambda chunk_id: (-scores[chunk_id], chunk_id))


def search(
    db: Session,
    user: Identity,
    question: str,
    embedder: Embeddings,
    reranker: Reranker | None = None,
    mode: Mode = "hybrid",
    limit: int = NOTICES,
) -> list[Hit]:
    rankings = []
    if mode != "keyword":
        rankings.append(by_meaning(db, user, embedder.embed_query(question)))
    if mode != "meaning":
        rankings.append(by_keywords(db, user, question))
    order = fuse(*rankings)
    parts = {
        part.id: part for part in db.scalars(select(NoticeChunk).where(NoticeChunk.id.in_(order)))
    }
    if mode == "hybrid_rerank" and order:
        if reranker is None:
            raise ValueError("hybrid_rerank needs a reranker")
        order = order[:CANDIDATES]
        scores = reranker.scores(question, [f"{parts[i].title}\n{parts[i].content}" for i in order])
        order = [i for _, i in sorted(zip(scores, order, strict=True), key=lambda x: -x[0])]
    grouped: dict[int, list[str]] = {}
    for chunk_id in order:
        notice_id = parts[chunk_id].notice_id
        if notice_id in grouped or len(grouped) < limit:
            grouped.setdefault(notice_id, []).append(parts[chunk_id].content)
    current = scope.current_notices(user).subquery()
    rows = {row.id: row for row in db.execute(select(current).where(current.c.id.in_(grouped)))}
    return [
        Hit(i, rows[i].title, rows[i].published_on, rows[i].body, tuple(texts))
        for i, texts in grouped.items()
        if i in rows
    ]


class NoticeRetriever(BaseRetriever):
    """The search as a LangChain retriever. The user is fixed when it is made, never by a caller."""

    db: Session
    user: Identity
    embedder: Embeddings
    reranker: object | None = None
    mode: Mode = "hybrid"

    def _get_relevant_documents(
        self, query: str, *, run_manager: CallbackManagerForRetrieverRun
    ) -> list[Document]:
        hits = search(self.db, self.user, query, self.embedder, self.reranker, self.mode)
        return [Document("\n".join(hit.parts), metadata={"hit": hit}) for hit in hits]
