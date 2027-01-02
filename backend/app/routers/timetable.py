"""The timetable editor and substitutes. PostgreSQL refuses two lessons at once as well."""

import datetime as dt
from typing import Annotated

from fastapi import APIRouter, Path, status
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app import scope
from app.changes import class_name, conflict, lock_school, note, teacher, unfit
from app.clock import school_today
from app.models import (
    SchoolClass,
    SchoolPeriod,
    Subject,
    Substitution,
    TeacherAssignment,
    TimetableSlot,
    User,
)
from app.schemas_school import Lesson, LessonIn, SubstitutionIn, SubstitutionOut
from app.security import AdminUser, Db, Identity, LeaderUser

router = APIRouter(tags=["timetable"])
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def _clock(value: dt.time) -> str:
    return f"{value.hour % 12 or 12}:{value.minute:02d}"


def refuse_clash(
    db: Session, user: Identity, chosen: User, weekday: int, period: int, besides: int = 0
) -> None:
    """Says where the teacher is at that time."""
    busy = db.execute(
        select(TimetableSlot, SchoolClass)
        .join(SchoolClass, SchoolClass.id == TimetableSlot.class_id)
        .where(
            TimetableSlot.school_id == user.school_id,
            TimetableSlot.teacher_id == chosen.id,
            TimetableSlot.weekday == weekday,
            TimetableSlot.period == period,
            TimetableSlot.id != besides,
        )
    ).first()
    if busy:
        slot, place = busy
        raise conflict(
            f"{chosen.full_name} teaches {class_name(place)} at {_clock(slot.starts_at)} "
            f"on {DAYS[weekday - 1]}"
        )
    day = db.scalar(
        select(Substitution.day)
        .where(
            Substitution.school_id == user.school_id,
            Substitution.substitute_id == chosen.id,
            Substitution.period == period,
            Substitution.day >= school_today(),
            func.extract("isodow", Substitution.day) == weekday,
        )
        .limit(1)
    )
    if day:
        raise conflict(f"{chosen.full_name} is a substitute in this period on {day:%d %B}")


def _slot(db: Session, user: Identity, class_id: int, weekday: int, period: int):
    return db.scalar(
        select(TimetableSlot).where(
            TimetableSlot.school_id == user.school_id,
            TimetableSlot.class_id == class_id,
            TimetableSlot.weekday == weekday,
            TimetableSlot.period == period,
        )
    )


@router.get("/timetable", response_model=list[Lesson])
def whole_timetable(user: LeaderUser, db: Db):
    """Every lesson of the week: shows who is free and how much each teacher teaches."""
    return db.scalars(
        select(TimetableSlot)
        .where(TimetableSlot.school_id == user.school_id)
        .order_by(TimetableSlot.class_id, TimetableSlot.weekday, TimetableSlot.period)
    ).all()


Weekday = Annotated[int, Path(ge=1, le=6)]
PeriodNo = Annotated[int, Path(ge=1, le=12)]


@router.put(
    "/classes/{class_id}/timetable/{weekday}/{period}", status_code=status.HTTP_204_NO_CONTENT
)
def place_lesson(
    class_id: int, weekday: Weekday, period: PeriodNo, body: LessonIn, user: AdminUser, db: Db
) -> None:
    school = lock_school(db, user)
    place = scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))
    subject = scope.get_or_404(
        db,
        select(Subject).where(Subject.school_id == user.school_id, Subject.id == body.subject_id),
    )
    chosen = teacher(db, user, body.teacher_id)
    times = db.scalar(
        select(SchoolPeriod).where(
            SchoolPeriod.school_id == user.school_id, SchoolPeriod.period == period
        )
    )
    if times is None or weekday > school.week_days:
        raise unfit("The school has no lesson at this time. See Settings")
    if not db.scalar(
        select(TeacherAssignment.id).where(
            TeacherAssignment.school_id == user.school_id,
            TeacherAssignment.teacher_id == chosen.id,
            TeacherAssignment.class_id == place.id,
            TeacherAssignment.subject_id == subject.id,
        )
    ):
        raise conflict(
            f"{chosen.full_name} does not teach {subject.name} in {class_name(place)}. "
            "Choose the teacher of this subject first"
        )
    if old := _slot(db, user, place.id, weekday, period):
        taken = db.scalar(select(Subject.name).where(Subject.id == old.subject_id))
        raise conflict(
            f"{class_name(place)} already has {taken} at {_clock(old.starts_at)} "
            f"on {DAYS[weekday - 1]}"
        )
    refuse_clash(db, user, chosen, weekday, period)
    db.add(
        TimetableSlot(
            school_id=user.school_id,
            class_id=place.id,
            subject_id=subject.id,
            teacher_id=chosen.id,
            weekday=weekday,
            period=period,
            starts_at=times.starts_at,
            ends_at=times.ends_at,
        )
    )
    when = f"{DAYS[weekday - 1]}, period {period}"
    note(db, user, "timetable", f"{class_name(place)}, {when}: {subject.name}, {chosen.full_name}")
    db.commit()


@router.delete(
    "/classes/{class_id}/timetable/{weekday}/{period}", status_code=status.HTTP_204_NO_CONTENT
)
def remove_lesson(
    class_id: int, weekday: Weekday, period: PeriodNo, user: AdminUser, db: Db
) -> None:
    lock_school(db, user)
    place = scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))
    slot = _slot(db, user, place.id, weekday, period)
    if slot is None:
        return
    db.delete(slot)
    # Without the lesson its coming substitutes must not open the class.
    db.execute(
        delete(Substitution).where(
            Substitution.school_id == user.school_id,
            Substitution.class_id == place.id,
            Substitution.period == period,
            Substitution.day >= school_today(),
            func.extract("isodow", Substitution.day) == weekday,
        )
    )
    when = f"{DAYS[weekday - 1]}, period {period}"
    note(db, user, "timetable", f"{class_name(place)}, {when}: now free")
    db.commit()


@router.get("/substitutions", response_model=list[SubstitutionOut])
def list_substitutions(day: dt.date, user: LeaderUser, db: Db):
    return db.scalars(
        select(Substitution)
        .where(Substitution.school_id == user.school_id, Substitution.day == day)
        .order_by(Substitution.period, Substitution.class_id)
    ).all()


@router.post("/substitutions", status_code=status.HTTP_201_CREATED, response_model=SubstitutionOut)
def add_substitution(body: SubstitutionIn, user: AdminUser, db: Db):
    """Another teacher for one lesson on one day. The class opens for them on that day only."""
    lock_school(db, user)
    if not school_today() <= body.day <= school_today() + dt.timedelta(days=60):
        raise unfit("Choose a day from today up to 60 days ahead")
    place = scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == body.class_id))
    weekday = body.day.isoweekday()
    slot = _slot(db, user, place.id, weekday, body.period)
    if slot is None:
        raise conflict(f"{class_name(place)} has no lesson in period {body.period} on this day")
    chosen = teacher(db, user, body.substitute_id)
    if chosen.id == slot.teacher_id:
        raise conflict(f"{chosen.full_name} is the teacher of this lesson")
    refuse_clash(db, user, chosen, weekday, body.period)
    if db.scalar(
        select(Substitution.id).where(
            Substitution.school_id == user.school_id,
            Substitution.day == body.day,
            Substitution.absent_id == chosen.id,
        )
    ):
        raise conflict(f"{chosen.full_name} is absent on this day too")
    row = Substitution(
        school_id=user.school_id,
        day=body.day,
        period=body.period,
        class_id=place.id,
        subject_id=slot.subject_id,
        absent_id=slot.teacher_id,
        substitute_id=chosen.id,
    )
    db.add(row)
    when = f"{body.day:%d %B}, period {body.period}"
    note(db, user, "timetable", f"{class_name(place)}, {when}: substitute {chosen.full_name}")
    db.commit()
    return row


@router.delete("/substitutions/{substitution_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_substitution(substitution_id: int, user: AdminUser, db: Db) -> None:
    lock_school(db, user)
    row = scope.get_or_404(
        db,
        select(Substitution).where(
            Substitution.school_id == user.school_id, Substitution.id == substitution_id
        ),
    )
    db.delete(row)
    note(db, user, "timetable", f"Took back the substitute on {row.day:%d %B}, period {row.period}")
    db.commit()
