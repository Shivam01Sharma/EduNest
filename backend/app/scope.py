"""What each role may see, written once and used by every endpoint.

Row-level security already limits rows to the school. These queries repeat the school
filter in code and add the role limits: teachers get their classes, parents their children.
Everything is read from the database at each request, so a changed assignment counts at once.
"""

import datetime as dt

from fastapi import HTTPException, status
from sqlalchemy import Select, exists, or_, select
from sqlalchemy.orm import Session, aliased

from app.clock import school_today
from app.models import (
    Audience,
    Department,
    ExamResult,
    Notice,
    ParentLink,
    Role,
    SchoolClass,
    Student,
    Subject,
    Substitution,
    TeacherAssignment,
)
from app.security import Identity


def children_ids(user: Identity) -> Select:
    return select(ParentLink.student_id).where(
        ParentLink.school_id == user.school_id, ParentLink.parent_id == user.user_id
    )


def _taught_class_ids(user: Identity) -> Select:
    return select(TeacherAssignment.class_id).where(
        TeacherAssignment.school_id == user.school_id,
        TeacherAssignment.teacher_id == user.user_id,
    )


def led_subject_ids(user: Identity) -> Select:
    """Subjects of the departments that this teacher heads."""
    return (
        select(Subject.id)
        .join(Department, Department.id == Subject.department_id)
        .where(Subject.school_id == user.school_id, Department.head_id == user.user_id)
    )


def _substitute_class_ids(user: Identity, day: dt.date) -> Select:
    return select(Substitution.class_id).where(
        Substitution.school_id == user.school_id,
        Substitution.substitute_id == user.user_id,
        Substitution.day == day,
    )


def own_class_ids(user: Identity) -> Select:
    """Classes whose attendance and risk a member of staff may read: all for those who lead the
    school, else those they teach or look after. Being head or substitute is not enough."""
    query = select(SchoolClass.id).where(SchoolClass.school_id == user.school_id)
    if user.leads:
        return query
    return query.where(
        or_(
            SchoolClass.class_teacher_id == user.user_id,
            SchoolClass.id.in_(_taught_class_ids(user)),
        )
    )


def marking_class_ids(user: Identity, day: dt.date) -> Select:
    """Classes whose attendance this user may mark on a day. Principals read and do not mark,
    except in classes they teach. A substitute may mark only the day itself."""
    query = select(SchoolClass.id).where(SchoolClass.school_id == user.school_id)
    if user.role is Role.admin:
        return query
    own = [
        SchoolClass.class_teacher_id == user.user_id,
        SchoolClass.id.in_(_taught_class_ids(user)),
    ]
    if day == school_today():
        own.append(SchoolClass.id.in_(_substitute_class_ids(user, day)))
    return query.where(or_(*own))


def class_ids(user: Identity) -> Select:
    """Classes whose list and timetable the user may read."""
    if user.role is Role.teacher and not user.leads:
        led = select(TeacherAssignment.class_id).where(
            TeacherAssignment.school_id == user.school_id,
            TeacherAssignment.subject_id.in_(led_subject_ids(user)),
        )
        return select(SchoolClass.id).where(
            SchoolClass.school_id == user.school_id,
            or_(
                SchoolClass.id.in_(own_class_ids(user)),
                SchoolClass.id.in_(led),
                SchoolClass.id.in_(_substitute_class_ids(user, school_today())),
            ),
        )
    if user.leads:
        return select(SchoolClass.id).where(SchoolClass.school_id == user.school_id)
    return select(Student.class_id).where(
        Student.school_id == user.school_id,
        Student.is_active,
        Student.id.in_(children_ids(user)),
    )


def classes(user: Identity) -> Select:
    return select(SchoolClass).where(
        SchoolClass.school_id == user.school_id, SchoolClass.id.in_(class_ids(user))
    )


def students(user: Identity) -> Select:
    """Students who have left are not here. Only the admin's pages list them."""
    query = select(Student).where(Student.school_id == user.school_id, Student.is_active)
    if user.leads:
        return query
    if user.role is Role.teacher:
        return query.where(Student.class_id.in_(class_ids(user)))
    return query.where(Student.id.in_(children_ids(user)))


def attendance_students(user: Identity) -> Select:
    """Students whose attendance over time the user may read."""
    query = students(user)
    if user.role is Role.teacher:
        return query.where(Student.class_id.in_(own_class_ids(user)))
    return query


def results(user: Identity) -> Select:
    """Marks. A class teacher reads every subject of the class, a subject teacher only the own
    subject there, a head the subjects of the department."""
    query = select(ExamResult).where(
        ExamResult.school_id == user.school_id,
        ExamResult.student_id.in_(students(user).with_only_columns(Student.id)),
    )
    if user.role is not Role.teacher or user.leads:
        return query
    looked_after = (
        select(Student.id)
        .join(SchoolClass, SchoolClass.id == Student.class_id)
        .where(
            Student.school_id == user.school_id,
            SchoolClass.class_teacher_id == user.user_id,
        )
    )
    teaches = (
        exists()
        .where(
            Student.id == ExamResult.student_id,
            TeacherAssignment.school_id == user.school_id,
            TeacherAssignment.class_id == Student.class_id,
            TeacherAssignment.subject_id == ExamResult.subject_id,
            TeacherAssignment.teacher_id == user.user_id,
        )
        .correlate(ExamResult)
    )
    return query.where(
        or_(
            ExamResult.student_id.in_(looked_after),
            ExamResult.subject_id.in_(led_subject_ids(user)),
            teaches,
        )
    )


def notices(user: Identity) -> Select:
    query = select(Notice).where(Notice.school_id == user.school_id)
    if user.leads:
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
