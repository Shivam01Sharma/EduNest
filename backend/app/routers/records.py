"""Students, attendance and exam results."""

import datetime as dt
from collections import Counter
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app import scope
from app.models import (
    Attendance,
    AttendanceStatus,
    ExamResult,
    Role,
    SchoolClass,
    Student,
    Subject,
    TeacherAssignment,
)
from app.schemas import (
    AttendanceIn,
    AttendanceOut,
    AttendanceSummary,
    ResultIn,
    ResultOut,
    StudentAttendanceOut,
    StudentOut,
)
from app.security import CurrentUser, Db, StaffUser

router = APIRouter(tags=["records"])


def _no_future(day: dt.date) -> None:
    if day > dt.datetime.now(ZoneInfo("Asia/Kolkata")).date():
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Date is in the future")


@router.get("/students", response_model=list[StudentOut])
def list_students(user: CurrentUser, db: Db):
    return db.scalars(scope.students(user).order_by(Student.class_id, Student.roll_no)).all()


@router.get("/students/{student_id}", response_model=StudentOut)
def get_student(student_id: int, user: CurrentUser, db: Db):
    return scope.get_or_404(db, scope.students(user).where(Student.id == student_id))


@router.get("/students/{student_id}/attendance")
def get_attendance(
    student_id: int,
    user: CurrentUser,
    db: Db,
    start: dt.date | None = None,
    end: dt.date | None = None,
) -> StudentAttendanceOut:
    scope.get_or_404(db, scope.students(user).where(Student.id == student_id))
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


@router.get("/students/{student_id}/results", response_model=list[ResultOut])
def get_results(student_id: int, user: CurrentUser, db: Db):
    scope.get_or_404(db, scope.students(user).where(Student.id == student_id))
    return db.scalars(
        select(ExamResult)
        .where(ExamResult.school_id == user.school_id, ExamResult.student_id == student_id)
        .order_by(ExamResult.exam_date, ExamResult.subject_id)
    ).all()


@router.get("/classes/{class_id}/attendance", response_model=list[AttendanceOut])
def get_class_attendance(class_id: int, day: dt.date, user: StaffUser, db: Db):
    scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))
    return db.scalars(
        select(Attendance)
        .join(Student, Student.id == Attendance.student_id)
        .where(
            Attendance.school_id == user.school_id,
            Student.class_id == class_id,
            Attendance.day == day,
        )
        .order_by(Student.roll_no)
    ).all()


@router.put("/classes/{class_id}/attendance", status_code=status.HTTP_204_NO_CONTENT)
def mark_attendance(class_id: int, body: AttendanceIn, user: StaffUser, db: Db) -> None:
    """Save or correct one day's attendance for a class."""
    scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))
    _no_future(body.day)
    in_class = set(
        db.scalars(
            select(Student.id).where(
                Student.school_id == user.school_id, Student.class_id == class_id
            )
        )
    )
    if any(entry.student_id not in in_class for entry in body.entries):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Student is not in this class")
    query = insert(Attendance).values(
        [
            {"school_id": user.school_id, "day": body.day, **entry.model_dump()}
            for entry in body.entries
        ]
    )
    db.execute(
        query.on_conflict_do_update(
            index_elements=["student_id", "day"], set_={"status": query.excluded.status}
        )
    )
    db.commit()


@router.put("/results", response_model=ResultOut)
def save_result(body: ResultIn, user: StaffUser, db: Db):
    """Save or correct one mark. Teachers can do this only for the subject they teach."""
    student = scope.get_or_404(db, scope.students(user).where(Student.id == body.student_id))
    scope.get_or_404(
        db,
        select(Subject).where(Subject.school_id == user.school_id, Subject.id == body.subject_id),
    )
    _no_future(body.exam_date)
    if user.role is Role.teacher and not db.scalar(
        select(TeacherAssignment.id).where(
            TeacherAssignment.school_id == user.school_id,
            TeacherAssignment.teacher_id == user.user_id,
            TeacherAssignment.class_id == student.class_id,
            TeacherAssignment.subject_id == body.subject_id,
        )
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not teach this subject here")
    values = body.model_dump()
    query = (
        insert(ExamResult)
        .values(school_id=user.school_id, **values)
        .on_conflict_do_update(
            index_elements=["student_id", "subject_id", "exam_name"],
            set_={key: values[key] for key in ("exam_date", "marks", "max_marks")},
        )
        .returning(ExamResult)
    )
    saved = ResultOut.model_validate(db.scalars(query).one())
    db.commit()
    return saved
