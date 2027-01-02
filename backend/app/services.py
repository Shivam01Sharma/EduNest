"""Read-only questions to the database, shared by the REST API and the assistant's tools.

Each function takes the logged-in user first and applies the limits in app/scope.py itself, so a
caller cannot forget them. What the user may not see gives 404, the same as what does not exist.
"""

import datetime as dt
from collections import Counter

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app import scope
from app.models import (
    Attendance,
    AttendanceStatus,
    ExamResult,
    RiskRecord,
    Role,
    SchoolClass,
    Student,
    Subject,
    TimetableSlot,
    User,
)
from app.risk import NOTE, assess
from app.schemas import (
    AttendanceOut,
    AttendanceSummary,
    ResultOut,
    RiskOut,
    SlotOut,
    StudentAttendanceOut,
)
from app.security import Identity


def _own_student(db: Session, user: Identity, student_id: int) -> Student:
    return scope.get_or_404(db, scope.students(user).where(Student.id == student_id))


def _full_class(db: Session, user: Identity, class_id: int) -> SchoolClass:
    """A class whose attendance and risk this user may read."""
    query = scope.classes(user).where(
        SchoolClass.id == class_id, SchoolClass.id.in_(scope.own_class_ids(user))
    )
    return scope.get_or_404(db, query)


def _own_class(db: Session, user: Identity, class_id: int) -> SchoolClass:
    return scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))


def _staff_only(user: Identity) -> None:
    """The endpoints check the role too. Here it also covers the assistant."""
    if user.role not in (Role.admin, Role.teacher):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role cannot do this")


def student_attendance(
    db: Session,
    user: Identity,
    student_id: int,
    start: dt.date | None = None,
    end: dt.date | None = None,
) -> StudentAttendanceOut:
    scope.get_or_404(db, scope.attendance_students(user).where(Student.id == student_id))
    query = select(Attendance).where(
        Attendance.school_id == user.school_id, Attendance.student_id == student_id
    )
    if start:
        query = query.where(Attendance.day >= start)
    if end:
        query = query.where(Attendance.day <= end)
    rows = db.scalars(query.order_by(Attendance.day)).all()
    counts = Counter(row.status for row in rows)
    attended = counts[AttendanceStatus.present] + counts[AttendanceStatus.late]
    return StudentAttendanceOut(
        summary=AttendanceSummary(
            present=counts[AttendanceStatus.present],
            late=counts[AttendanceStatus.late],
            absent=counts[AttendanceStatus.absent],
            attended_percent=round(100 * attended / len(rows), 1) if rows else None,
        ),
        records=[AttendanceOut.model_validate(row) for row in rows],
    )


def student_results(db: Session, user: Identity, student_id: int) -> list[ResultOut]:
    _own_student(db, user, student_id)
    rows = db.scalars(
        scope.results(user)
        .where(ExamResult.student_id == student_id)
        .order_by(ExamResult.exam_date, ExamResult.subject_id)
    )
    return [ResultOut.model_validate(row) for row in rows]


def sees_all_results(db: Session, user: Identity, student_id: int) -> bool:
    """False for a teacher who may read only some of this student's subjects."""
    seen = (
        scope.results(user)
        .where(ExamResult.student_id == student_id)
        .with_only_columns(ExamResult.id)
    )
    hidden = select(ExamResult.id).where(
        ExamResult.school_id == user.school_id,
        ExamResult.student_id == student_id,
        ExamResult.id.not_in(seen),
    )
    return db.scalar(hidden.limit(1)) is None


def class_attendance(
    db: Session, user: Identity, class_id: int, day: dt.date
) -> list[AttendanceOut]:
    _staff_only(user)
    allowed = or_(
        SchoolClass.id.in_(scope.own_class_ids(user)),
        SchoolClass.id.in_(scope.marking_class_ids(user, day)),
    )
    scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id, allowed))
    rows = db.scalars(
        select(Attendance)
        .join(Student, Student.id == Attendance.student_id)
        .where(
            Attendance.school_id == user.school_id,
            Student.is_active,
            Student.class_id == class_id,
            Attendance.day == day,
        )
        .order_by(Student.roll_no)
    )
    return [AttendanceOut.model_validate(row) for row in rows]


def class_timetable(db: Session, user: Identity, class_id: int) -> list[SlotOut]:
    _own_class(db, user, class_id)
    rows = db.execute(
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
    )
    return [SlotOut.model_validate(row) for row in rows]


def _risk_answers(records: list[RiskRecord]) -> list[RiskOut]:
    results = assess([record.features for record in records])
    return [
        RiskOut(
            student_id=record.student_id,
            score=result.score,
            flagged=result.flagged,
            signals=result.signals,
            as_of_day=record.as_of_day,
            model_version=result.model_version,
            is_demo=record.is_demo,
            data_label=record.source,
            note=NOTE,
        )
        for record, result in zip(records, results, strict=True)
    ]


def student_risk(db: Session, user: Identity, student_id: int) -> RiskOut:
    _staff_only(user)
    scope.get_or_404(db, scope.attendance_students(user).where(Student.id == student_id))
    record = scope.get_or_404(
        db,
        select(RiskRecord).where(
            RiskRecord.school_id == user.school_id, RiskRecord.student_id == student_id
        ),
    )
    return _risk_answers([record])[0]


def class_risk(db: Session, user: Identity, class_id: int) -> list[RiskOut]:
    """Everyone in the class who has a record, highest score first."""
    _staff_only(user)
    _full_class(db, user, class_id)
    records = db.scalars(
        select(RiskRecord)
        .join(Student, Student.id == RiskRecord.student_id)
        .where(
            RiskRecord.school_id == user.school_id,
            Student.class_id == class_id,
            Student.is_active,
        )
        .order_by(Student.roll_no)
    ).all()
    return sorted(_risk_answers(list(records)), key=lambda answer: -answer.score)
