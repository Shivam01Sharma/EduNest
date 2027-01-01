from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from langchain_core.embeddings import Embeddings
from pydantic import ValidationError
from sqlalchemy import func, insert, select
from sqlalchemy.orm import Session, aliased

from app import scope
from app.clock import school_today
from app.models import Audience, Notice, NoticeChunk, School, SchoolClass
from app.rag.documents import MAX_BYTES, BadDocument, read_document
from app.rag.embedding import get_embedder
from app.rag.index import chunk_rows
from app.schemas import NoticeIn, NoticeIndexOut, NoticeOut
from app.security import AdminUser, CurrentUser, Db, Identity

router = APIRouter(prefix="/notices", tags=["notices"])
Embedder = Annotated[Embeddings, Depends(get_embedder)]


@router.get("", response_model=list[NoticeOut])
def list_notices(user: CurrentUser, db: Db):
    query = scope.notices(user).order_by(Notice.published_on.desc(), Notice.id.desc())
    return db.scalars(query).all()


@router.get("/index", response_model=list[NoticeIndexOut])
def index_status(user: AdminUser, db: Db):
    """What the assistant can find of each notice."""
    newer = aliased(Notice)
    return db.execute(
        select(
            Notice.id.label("notice_id"),
            func.count(NoticeChunk.id).label("parts"),
            newer.id.label("replaced_by"),
        )
        .outerjoin(
            NoticeChunk,
            (NoticeChunk.school_id == Notice.school_id) & (NoticeChunk.notice_id == Notice.id),
        )
        .outerjoin(newer, (newer.school_id == Notice.school_id) & (newer.replaces_id == Notice.id))
        .where(Notice.school_id == user.school_id)
        .group_by(Notice.id, newer.id)
        .order_by(Notice.id)
    ).all()


@router.get("/{notice_id}", response_model=NoticeOut)
def get_notice(notice_id: int, user: CurrentUser, db: Db):
    return scope.get_or_404(db, scope.notices(user).where(Notice.id == notice_id))


def save(body: NoticeIn, user: Identity, db: Session, embedder: Embeddings) -> Notice:
    """Store a notice and its searchable parts together, or neither."""
    school = scope.get_or_404(db, select(School).where(School.id == user.school_id))
    if body.class_id is not None:
        scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == body.class_id))
    if body.replaces_id is not None:
        old = scope.get_or_404(db, scope.notices(user).where(Notice.id == body.replaces_id))
        if (old.audience, old.class_id) != (body.audience, body.class_id):
            # Otherwise some readers would lose the old notice and never see the new one.
            raise HTTPException(
                status.HTTP_422_UNPROCESSABLE_CONTENT,
                "A notice must have the same audience and class as the one it replaces",
            )
        if db.scalar(select(Notice.id).where(Notice.replaces_id == old.id)):
            raise HTTPException(status.HTTP_409_CONFLICT, "That notice is already replaced")
    notice = Notice(
        school_id=user.school_id,
        published_on=school_today(),
        is_demo=school.is_demo,
        **body.model_dump(),
    )
    db.add(notice)
    db.flush()
    rows = chunk_rows([(notice.id, notice.title, notice.body)], embedder)
    db.execute(insert(NoticeChunk), [{"school_id": user.school_id, **row} for row in rows])
    db.commit()
    return notice


@router.post("", status_code=status.HTTP_201_CREATED, response_model=NoticeOut)
def create_notice(body: NoticeIn, user: AdminUser, db: Db, embedder: Embedder):
    return save(body, user, db, embedder)


@router.post("/upload", status_code=status.HTTP_201_CREATED, response_model=NoticeOut)
def upload_notice(
    user: AdminUser,
    db: Db,
    embedder: Embedder,
    file: Annotated[UploadFile, File(description="A .txt or .pdf file, at most 2 MB")],
    title: Annotated[str, Form()],
    audience: Annotated[Audience, Form()],
    class_id: Annotated[int | None, Form()] = None,
    replaces_id: Annotated[int | None, Form()] = None,
):
    try:
        text = read_document(file.filename or "", file.file.read(MAX_BYTES + 1))
        body = NoticeIn(
            title=title, body=text, audience=audience, class_id=class_id, replaces_id=replaces_id
        )
    except BadDocument as error:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(error)) from error
    except ValidationError as error:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, "The title must have 1 to 200 characters"
        ) from error
    return save(body, user, db, embedder)


@router.delete("/{notice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_notice(notice_id: int, user: AdminUser, db: Db) -> None:
    db.delete(scope.get_or_404(db, scope.notices(user).where(Notice.id == notice_id)))
    db.commit()
