"""What each role may see, written once and used by every endpoint.

Row-level security already limits rows to the school. These queries repeat the school
filter in code and add the role limits: teachers get their classes, parents their children.
"""

from fastapi import HTTPException, status
from sqlalchemy import Select, exists, or_, select
from sqlalchemy.orm import Session, aliased

from app.models import (
    Audience,
    Notice,
    ParentLink,
    Role,
    SchoolClass,
    Student,
    TeacherAssignment,
)
from app.security import Identity


def children_ids(user: Identity) -> Select:
    return select(ParentLink.student_id).where(
        ParentLink.school_id == user.school_id, ParentLink.parent_id == user.user_id
    )


def class_ids(user: Identity) -> Select:
    if user.role is Role.admin:
        return select(SchoolClass.id).where(SchoolClass.school_id == user.school_id)
    if user.role is Role.teacher:
        return select(TeacherAssignment.class_id).where(
            TeacherAssignment.school_id == user.school_id,
            TeacherAssignment.teacher_id == user.user_id,
        )
    return select(Student.class_id).where(
        Student.school_id == user.school_id, Student.id.in_(children_ids(user))
    )


def classes(user: Identity) -> Select:
    return select(SchoolClass).where(
        SchoolClass.school_id == user.school_id, SchoolClass.id.in_(class_ids(user))
    )


def students(user: Identity) -> Select:
    query = select(Student).where(Student.school_id == user.school_id)
    if user.role is Role.admin:
        return query
    if user.role is Role.teacher:
        return query.where(Student.class_id.in_(class_ids(user)))
    return query.where(Student.id.in_(children_ids(user)))


def notices(user: Identity) -> Select:
    query = select(Notice).where(Notice.school_id == user.school_id)
    if user.role is Role.admin:
        return query
    own = Audience.teachers if user.role is Role.teacher else Audience.parents
    return query.where(
        Notice.audience.in_([Audience.all, own]),
        or_(Notice.class_id.is_(None), Notice.class_id.in_(class_ids(user))),
    )


def current_notices(user: Identity) -> Select:
    """Notices the user may read, without those that a newer notice replaces."""
    newer = aliased(Notice)
    replaced = exists().where(newer.school_id == user.school_id, newer.replaces_id == Notice.id)
    return notices(user).where(~replaced)


def get_or_404(db: Session, query: Select):
    """Same answer for "does not exist" and "not yours", so nothing is given away."""
    row = db.scalar(query)
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Not found")
    return row
