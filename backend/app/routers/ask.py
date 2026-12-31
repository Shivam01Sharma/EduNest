from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from langchain_core.embeddings import Embeddings
from langchain_core.runnables import Runnable

from app.config import get_settings
from app.rag.answer import ProviderError, ask, get_writer
from app.rag.embedding import Reranker, get_embedder, get_reranker
from app.schemas import AskIn, AskOut, SourceOut
from app.security import CurrentUser, Db

router = APIRouter(prefix="/ask", tags=["assistant"])


def writer() -> Runnable:
    try:
        return get_writer()
    except ProviderError as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The assistant is not set up"
        ) from error


def reranker() -> Reranker | None:
    return get_reranker() if get_settings().search_mode == "hybrid_rerank" else None


@router.post("", response_model=AskOut)
def ask_notices(
    body: AskIn,
    user: CurrentUser,
    db: Db,
    embedder: Annotated[Embeddings, Depends(get_embedder)],
    model: Annotated[Runnable, Depends(writer)],
    rerank: Annotated[Reranker | None, Depends(reranker)],
):
    try:
        answer = ask(db, user, body.question, embedder, model, rerank, get_settings().search_mode)
    except ProviderError as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE,
            "The assistant is busy. Please try again in a minute.",
        ) from error
    return AskOut(
        found=answer.found,
        answer=answer.text,
        sources=[SourceOut.model_validate(source) for source in answer.sources],
    )
