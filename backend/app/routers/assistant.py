"""The assistant as a stream of server-sent events, and the user's saved chats."""

import json
import logging
from collections.abc import Iterator
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from langchain_core.embeddings import Embeddings
from sqlalchemy.orm import Session

from app.agent import chats, replies
from app.agent.graph import HISTORY, Models, answer, get_models
from app.agent.tools import Context
from app.clock import school_today
from app.config import get_settings
from app.db import get_engine, set_school
from app.models import Chat
from app.rag.answer import ProviderError
from app.rag.embedding import Reranker, get_embedder, get_reranker
from app.schemas import AssistantIn, ChatMessageOut, ChatOut
from app.security import CurrentUser, Db, Identity

router = APIRouter(tags=["assistant"])
log = logging.getLogger("edunest.assistant")


def models() -> Models:
    try:
        return get_models()
    except ProviderError as error:
        raise HTTPException(
            status.HTTP_503_SERVICE_UNAVAILABLE, "The assistant is not set up"
        ) from error


def reranker() -> Reranker | None:
    return get_reranker() if get_settings().search_mode == "hybrid_rerank" else None


def _event(kind: str, data: dict) -> str:
    return f"event: {kind}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"


def _stream(
    user: Identity,
    body: AssistantIn,
    history: list[dict],
    embedder: Embeddings,
    ready: Models,
    rerank: Reranker | None,
) -> Iterator[str]:
    # The request's own session is closed before a stream ends, so the stream has its own.
    with Session(get_engine()) as db:
        set_school(db, user.school_id)
        ctx = Context(db, user, embedder, school_today(), rerank)
        try:
            for event in answer(ctx, ready, body.question, history):
                if event.kind != "finish":
                    yield _event(event.kind, event.data)
                    continue
                chat_id = chats.save(db, user, body.chat_id, body.question, event.data)
                yield _event("finish", {"outcome": event.data["outcome"], "chat_id": chat_id})
        except ProviderError:
            yield _event("error", {"message": replies.BUSY})
        except HTTPException as error:
            yield _event("error", {"message": error.detail})
        except Exception:
            log.exception("The assistant failed")
            yield _event("error", {"message": "Something went wrong. Please try again."})


@router.post("/assistant")
def ask_assistant(
    body: AssistantIn,
    user: CurrentUser,
    db: Db,
    embedder: Annotated[Embeddings, Depends(get_embedder)],
    ready: Annotated[Models, Depends(models)],
    rerank: Annotated[Reranker | None, Depends(reranker)],
) -> StreamingResponse:
    """Events: route, tool (with the raw record), answer (one per sentence), sources, finish.
    If something fails, the last event is error."""
    history = []
    if body.chat_id is not None:
        rows = chats.messages(db, user, body.chat_id, last=HISTORY)
        history = [{"question": row.question, **row.understood} for row in rows]
    db.rollback()
    return StreamingResponse(
        _stream(user, body, history, embedder, ready, rerank),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )


@router.get("/chats", response_model=list[ChatOut])
def list_chats(user: CurrentUser, db: Db):
    return db.scalars(chats.own_chats(user).order_by(Chat.id.desc())).all()


@router.get("/chats/{chat_id}", response_model=list[ChatMessageOut])
def get_messages(chat_id: int, user: CurrentUser, db: Db):
    return chats.messages(db, user, chat_id)


@router.delete("/chats/{chat_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_chat(chat_id: int, user: CurrentUser, db: Db) -> None:
    chats.remove(db, user, chat_id)


@router.delete("/chats", status_code=status.HTTP_204_NO_CONTENT)
def delete_all_chats(user: CurrentUser, db: Db) -> None:
    chats.remove(db, user)
