"""The real embedding model and reranker, on the demo notices."""

import pytest

from app.rag.embedding import get_embedder, get_reranker
from app.rag.index import chunk_rows

NOTICES = [
    (1, "Bus timing", "The first school bus leaves at 7:10 am."),
    (2, "Quarterly fee", "The fee is Rs 4,200. Pay it by 10 January 2027."),
    (3, "Library", "Students may borrow three books for 14 days."),
]
QUESTIONS = [
    ("How much do I have to pay?", 2),
    ("Fees kitni hai aur kab tak deni hai?", 2),
    ("Subah bus kitne baje nikalti hai?", 1),
    ("How long can my son keep a storybook?", 3),
]


@pytest.mark.parametrize(("question", "expected"), QUESTIONS)
def test_meaning_finds_the_notice_in_english_and_hinglish(question, expected):
    rows = chunk_rows(NOTICES, get_embedder())
    asked = get_embedder().embed_query(question)
    assert len(asked) == 384
    scores = {
        row["notice_id"]: sum(a * b for a, b in zip(row["embedding"], asked, strict=True))
        for row in rows
    }
    assert max(scores, key=scores.get) == expected


def test_queries_and_passages_get_different_prefixes():
    embedder = get_embedder()
    assert embedder.embed_query("fee") != pytest.approx(embedder.embed_documents(["fee"])[0])


def test_reranker_puts_the_answer_first():
    scores = get_reranker().scores("When does the bus leave?", [body for _, _, body in NOTICES])
    assert scores.index(max(scores)) == 0
