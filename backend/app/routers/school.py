"""School details, people, classes, subjects and timetable."""

from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app import scope
from app.models import (
    ParentLink,
    Role,
    School,
    SchoolClass,
    Student,
    Subject,
    TeacherAssignment,
    TimetableSlot,
    User,
)
from app.schemas import (
    AssignmentOut,
    ClassOut,
    ParentLinkOut,
    SchoolOut,
    SlotOut,
    StudentOut,
    SubjectOut,
    UserOut,
)
from app.security import AdminUser, CurrentUser, Db, StaffUser

router = APIRouter(tags=["school"])


@router.get("/school", response_model=SchoolOut)
def get_school(user: CurrentUser, db: Db):
    return scope.get_or_404(db, select(School).where(School.id == user.school_id))


@router.get("/users", response_model=list[UserOut])
def list_users(user: AdminUser, db: Db, role: Annotated[Role | None, Query()] = None):
    query = select(User).where(User.school_id == user.school_id).order_by(User.id)
    return db.scalars(query.where(User.role == role) if role else query).all()


@router.get("/parent-links", response_model=list[ParentLinkOut])
def list_parent_links(user: AdminUser, db: Db):
    return db.scalars(
        select(ParentLink).where(ParentLink.school_id == user.school_id).order_by(ParentLink.id)
    ).all()


@router.get("/teacher-assignments", response_model=list[AssignmentOut])
def list_assignments(user: StaffUser, db: Db):
    query = (
        select(TeacherAssignment)
        .where(TeacherAssignment.school_id == user.school_id)
        .order_by(TeacherAssignment.id)
    )
    if user.role is Role.teacher:
        query = query.where(TeacherAssignment.teacher_id == user.user_id)
    return db.scalars(query).all()


@router.get("/subjects", response_model=list[SubjectOut])
def list_subjects(user: CurrentUser, db: Db):
    return db.scalars(
        select(Subject).where(Subject.school_id == user.school_id).order_by(Subject.id)
    ).all()


@router.get("/classes", response_model=list[ClassOut])
def list_classes(user: CurrentUser, db: Db):
    query = scope.classes(user).order_by(SchoolClass.grade, SchoolClass.section)
    return db.scalars(query).all()


@router.get("/classes/{class_id}/students", response_model=list[StudentOut])
def list_class_students(class_id: int, user: StaffUser, db: Db):
    scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))
    query = scope.students(user).where(Student.class_id == class_id).order_by(Student.roll_no)
    return db.scalars(query).all()


@router.get("/classes/{class_id}/timetable", response_model=list[SlotOut])
def get_timetable(class_id: int, user: CurrentUser, db: Db):
    scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))
    return db.execute(
        select(
            TimetableSlot.class_id,
            TimetableSlot.subject_id,
            Subject.name.label("subject_name"),
            User.full_name.label("teacher_name"),
            TimetableSlot.weekday,
            TimetableSlot.period,
            TimetableSlot.starts_at,
            TimetableSlot.ends_at,
        )
        .join(Subject, Subject.id == TimetableSlot.subject_id)
        .join(User, User.id == TimetableSlot.teacher_id)
        .where(TimetableSlot.school_id == user.school_id, TimetableSlot.class_id == class_id)
        .order_by(TimetableSlot.weekday, TimetableSlot.period)
    ).all()
