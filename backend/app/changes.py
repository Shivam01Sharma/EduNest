"""Shared by everything that changes the school: one change at a time, clear words, history."""

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import scope
from app.models import Change, Role, School, SchoolClass, User
from app.security import Identity

# Rules that PostgreSQL keeps even if two people save at the same moment.
WORDS = {
    "users_id_limit": "All staff IDs of this school are used. Switch off an ID that is not needed",
    "students_id_limit": "All student IDs of this school are used. "
    "Switch off an ID that is not needed",
    # Emails are unique over all schools, so this does not say where the email is used.
    "uq_users_email": "This email cannot be used. Choose another one or leave it empty",
    "uq_students_school_id_admission_no": "Another student has this admission number",
    "uq_students_class_id_roll_no": "This roll number is taken in the class",
    "uq_classes_school_id_academic_year_grade_section": "This class exists already",
    "uq_subjects_school_id_code": "Another subject has this code",
    "uq_departments_school_id_name": "This department exists already",
    "uq_timetable_slots_class_id_weekday_period": "The class already has a lesson then",
    "uq_timetable_slots_teacher_id_weekday_period": "The teacher already has a lesson then",
    "uq_substitutions_class_id_day_period": "This lesson already has a substitute",
    "uq_substitutions_substitute_id_day_period": "This teacher is already a substitute then",
}


def words_for(error: IntegrityError) -> str | None:
    return WORDS.get(getattr(getattr(error.orig, "diag", None), "constraint_name", None) or "")


def conflict(words: str) -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, words)


def unfit(words: str) -> HTTPException:
    return HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, words)


def lock_school(db: Session, user: Identity) -> School:
    """Two changes of one school wait for each other, so a check stays true until it is saved."""
    return db.scalars(
        select(School)
        .where(School.id == user.school_id)
        .with_for_update(key_share=True)
        .execution_options(populate_existing=True)
    ).one()


def note(db: Session, user: Identity, kind: str, what: str) -> None:
    """A line of the history. Never put a password, an email or a private text in it."""
    db.add(Change(school_id=user.school_id, user_id=user.user_id, kind=kind, what=what[:300]))


def teacher(db: Session, user: Identity, teacher_id: int) -> User:
    found = scope.get_or_404(
        db,
        select(User).where(
            User.school_id == user.school_id, User.id == teacher_id, User.role == Role.teacher
        ),
    )
    if not found.is_active:
        raise conflict(f"The login of {found.full_name} is switched off")
    return found


def class_name(row: SchoolClass) -> str:
    return f"{row.grade}-{row.section}"
