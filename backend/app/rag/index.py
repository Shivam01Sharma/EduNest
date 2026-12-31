"""Split a notice into parts and embed them."""

from langchain_core.embeddings import Embeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

CHUNK_SIZE = 500
CHUNK_OVERLAP = 80

splitter = RecursiveCharacterTextSplitter(
    chunk_size=CHUNK_SIZE,
    chunk_overlap=CHUNK_OVERLAP,
    separators=["\n\n", "\n", ". ", " ", ""],
    keep_separator="end",
)


def chunk_rows(notices: list[tuple[int, str, str]], embedder: Embeddings) -> list[dict]:
    """Rows for notice_chunks from (notice id, title, body). The title gives each part context."""
    rows = [
        {"notice_id": notice_id, "position": position, "title": title, "content": content}
        for notice_id, title, body in notices
        for position, content in enumerate(splitter.split_text(body))
    ]
    vectors = embedder.embed_documents([f"{row['title']}\n{row['content']}" for row in rows])
    return [row | {"embedding": vector} for row, vector in zip(rows, vectors, strict=True)]
