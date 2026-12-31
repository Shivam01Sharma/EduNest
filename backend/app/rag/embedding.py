"""The two local models. Versions are fixed, so stored vectors always match new questions."""

from functools import lru_cache
from threading import Lock
from typing import Protocol

from langchain_core.embeddings import Embeddings

EMBEDDER = "intfloat/multilingual-e5-small"
EMBEDDER_REVISION = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
RERANKER = "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1"
RERANKER_REVISION = "1427fd652930e4ba29e8149678df786c240d8825"

_loading = Lock()


class E5Embeddings(Embeddings):
    """E5 was trained with these prefixes and searches badly without them."""

    def __init__(self) -> None:
        from sentence_transformers import SentenceTransformer  # slow import, only when used

        self.model = SentenceTransformer(EMBEDDER, revision=EMBEDDER_REVISION, device="cpu")

    def _embed(self, texts: list[str]) -> list[list[float]]:
        return self.model.encode(texts, normalize_embeddings=True, batch_size=16).tolist()

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed([f"passage: {text}" for text in texts])

    def embed_query(self, text: str) -> list[float]:
        return self._embed([f"query: {text}"])[0]


class Reranker(Protocol):
    def scores(self, question: str, passages: list[str]) -> list[float]: ...


class CrossEncoderReranker:
    """Reads the question and a passage together: slower than vectors, often more exact."""

    def __init__(self) -> None:
        from sentence_transformers import CrossEncoder

        self.model = CrossEncoder(RERANKER, revision=RERANKER_REVISION, device="cpu")

    def scores(self, question: str, passages: list[str]) -> list[float]:
        return self.model.predict([(question, passage) for passage in passages]).tolist()


@lru_cache
def _embedder() -> Embeddings:
    return E5Embeddings()


@lru_cache
def _reranker() -> Reranker:
    return CrossEncoderReranker()


def get_embedder() -> Embeddings:
    with _loading:  # two first requests must not load the model twice
        return _embedder()


def get_reranker() -> Reranker:
    with _loading:
        return _reranker()
