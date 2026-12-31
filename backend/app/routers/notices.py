import datetime as dt
from zoneinfo import ZoneInfo

from fastapi import APIRouter, status
from sqlalchemy import select

from app import scope
from app.models import Notice, School, SchoolClass
from app.schemas import NoticeIn, NoticeOut
from app.security import AdminUser, CurrentUser, Db

router = APIRouter(prefix="/notices", tags=["notices"])


@router.get("", response_model=list[NoticeOut])
def list_notices(user: CurrentUser, db: Db):
    query = scope.notices(user).order_by(Notice.published_on.desc(), Notice.id.desc())
    return db.scalars(query).all()


@router.get("/{notice_id}", response_model=NoticeOut)
def get_notice(notice_id: int, user: CurrentUser, db: Db):
    return scope.get_or_404(db, scope.notices(user).where(Notice.id == notice_id))


@router.post("", status_code=status.HTTP_201_CREATED, response_model=NoticeOut)
def create_notice(body: NoticeIn, user: AdminUser, db: Db):
    school = scope.get_or_404(db, select(School).where(School.id == user.school_id))
    if body.class_id is not None:
        scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == body.class_id))
    notice = Notice(
        school_id=user.school_id,
        published_on=dt.datetime.now(ZoneInfo("Asia/Kolkata")).date(),
        is_demo=school.is_demo,
        **body.model_dump(),
    )
    db.add(notice)
    db.commit()
    return notice


@router.delete("/{notice_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_notice(notice_id: int, user: AdminUser, db: Db) -> None:
    db.delete(scope.get_or_404(db, scope.notices(user).where(Notice.id == notice_id)))
    db.commit()
