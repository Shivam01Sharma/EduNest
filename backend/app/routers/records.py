"""Students, attendance and exam results."""

import datetime as dt

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app import scope, services
from app.clock import school_today
from app.models import (
    Attendance,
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
    ResultIn,
    ResultOut,
    StudentAttendanceOut,
    StudentOut,
)
from app.security import CurrentUser, Db, StaffUser

router = APIRouter(tags=["records"])


def _no_future(day: dt.date) -> None:
    if day > school_today():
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
    return services.student_attendance(db, user, student_id, start, end)


@router.get("/students/{student_id}/results")
def get_results(student_id: int, user: CurrentUser, db: Db) -> list[ResultOut]:
    return services.student_results(db, user, student_id)


@router.get("/classes/{class_id}/attendance")
def get_class_attendance(
    class_id: int, day: dt.date, user: StaffUser, db: Db
) -> list[AttendanceOut]:
    return services.class_attendance(db, user, class_id, day)


@router.put("/classes/{class_id}/attendance", status_code=status.HTTP_204_NO_CONTENT)
def mark_attendance(class_id: int, body: AttendanceIn, user: StaffUser, db: Db) -> None:
    """Save or correct one day's attendance for a class."""
    _no_future(body.day)
    allowed = scope.marking_class_ids(user, body.day)
    scope.get_or_404(
        db, scope.classes(user).where(SchoolClass.id == class_id, SchoolClass.id.in_(allowed))
    )
    in_class = set(
        db.scalars(
            select(Student.id).where(
                Student.school_id == user.school_id,
                Student.class_id == class_id,
                Student.is_active,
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
