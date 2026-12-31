"""Load an embedding model and rank the notices of one benchmark part with it."""

import hashlib
from pathlib import Path

import numpy as np

from search import benchmark, config, metrics

QUERY, PASSAGE = "query: ", "passage: "  # E5 was trained with these


def file_sha256(path: Path) -> str:
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def load_model(path: str | None = None, device: str = "cpu"):
    """The original model, or the fine-tuned one saved at path."""
    from sentence_transformers import SentenceTransformer

    if path is None:
        return SentenceTransformer(config.BASE, revision=config.BASE_REVISION, device=device)
    return SentenceTransformer(path, device=device)


def refuse_changed_benchmark() -> None:
    now = {name: benchmark.sha256(name) for name in benchmark.PARTS}
    if now != config.BENCHMARK_SHA256:
        raise SystemExit("The benchmark is not the approved one.")


def rank_part(model, part: benchmark.Part) -> np.ndarray:
    def vectors(texts: list[str]) -> np.ndarray:
        return model.encode(texts, normalize_embeddings=True, batch_size=16)

    place = {notice.id: i for i, notice in enumerate(part.notices)}
    return metrics.ranks(
        vectors([QUERY + q.text for q in part.questions]),
        vectors([PASSAGE + n.text for n in part.notices]),
        np.array([place[q.notice] for q in part.questions]),
    )


def by_language(places: np.ndarray, part: benchmark.Part) -> dict[str, dict[str, float]]:
    languages = np.array([q.language for q in part.questions])
    return {"all": metrics.summary(places)} | {
        name: metrics.summary(places[languages == name]) for name in ("english", "hinglish")
    }
