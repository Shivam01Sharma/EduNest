"""The teacher's morning list: flagged students, the reasons, and how their records are moving."""

import datetime as dt
from collections import defaultdict

from fastapi import APIRouter
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import scope, services
from app.models import Attendance, AttendanceStatus, ExamResult, SchoolClass, Student
from app.schemas import BellOut, BellStudent, LastDayOut, TrendOut, TrendPoint
from app.security import Db, Identity, StaffUser

router = APIRouter(tags=["early bell"])
WEEKS = 6
CHANGE = 5  # percentage points; a smaller move is called steady


def trend(points: list[TrendPoint], before: float | None, now: float | None) -> TrendOut:
    if before is None or now is None:
        return TrendOut(points=points, direction=None, change=None)
    change = round(now - before, 1)
    direction = "falling" if change <= -CHANGE else "rising" if change >= CHANGE else "steady"
    return TrendOut(points=points, direction=direction, change=change)


def _percent(marks: list[bool]) -> float | None:
    return round(100 * sum(marks) / len(marks), 1) if marks else None


def attendance_trend(days: dict[dt.date, bool], weeks: list[dt.date]) -> TrendOut:
    """Percent attended per week. The later half of the weeks is compared with the earlier half."""
    by_week = {week: [] for week in weeks}
    for day, attended in days.items():
        week = day - dt.timedelta(days=day.weekday())
        if week in by_week:
            by_week[week].append(attended)
    points = [
        TrendPoint(label=f"{week.day} {week:%b}", percent=_percent(marks))
        for week, marks in by_week.items()
    ]
    half = len(weeks) // 2
    early, late = (
        [mark for week in part for mark in by_week[week]] for part in (weeks[:half], weeks[half:])
    )
    return trend(points, _percent(early), _percent(late))


def marks_trend(exams: list[tuple[str, float]]) -> TrendOut:
    """Average percent per exam, oldest first. The last exam is compared with the one before."""
    points = [TrendPoint(label=name, percent=round(float(value), 1)) for name, value in exams]
    last = [point.percent for point in points[-2:]]
    return trend(points, last[0] if len(last) == 2 else None, last[-1] if last else None)


def last_marked_day(db: Session, user: Identity) -> dt.date | None:
    """The last day marked for anyone this user may see, flagged or not."""
    own = scope.attendance_students(user).with_only_columns(Student.id)
    return db.scalar(
        select(func.max(Attendance.day)).where(
            Attendance.school_id == user.school_id, Attendance.student_id.in_(own)
        )
    )


def _attendance(
    db: Session, user: Identity, ids: list[int], last: dt.date | None
) -> dict[int, dict[dt.date, bool]]:
    found: dict[int, dict[dt.date, bool]] = defaultdict(dict)
    if last is not None:
        rows = db.execute(
            select(Attendance.student_id, Attendance.day, Attendance.status).where(
                Attendance.school_id == user.school_id,
                Attendance.student_id.in_(ids),
                Attendance.day > last - dt.timedelta(weeks=3 * WEEKS),  # room for holidays
            )
        )
        for student_id, day, status in rows:
            found[student_id][day] = status != AttendanceStatus.absent
    return found


def _exams(db: Session, user: Identity, ids: list[int]) -> dict[int, list[tuple[str, float]]]:
    own = scope.results(user).with_only_columns(ExamResult.id)
    rows = db.execute(
        select(
            ExamResult.student_id,
            ExamResult.exam_name,
            func.avg(100 * ExamResult.marks / ExamResult.max_marks),
        )
        .where(ExamResult.student_id.in_(ids), ExamResult.id.in_(own))
        .group_by(ExamResult.student_id, ExamResult.exam_name)
        .order_by(func.min(ExamResult.exam_date))
    )
    found = defaultdict(list)
    for student_id, name, percent in rows:
        found[student_id].append((name, percent))
    return found


@router.get("/attendance/last-day")
def last_day(user: StaffUser, db: Db) -> LastDayOut:
    return LastDayOut(day=last_marked_day(db, user))


@router.get("/early-bell")
def early_bell(user: StaffUser, db: Db) -> BellOut:
    """Flagged students in the classes this user may see, highest score first."""
    classes = db.scalars(
        scope.classes(user)
        .where(SchoolClass.id.in_(scope.own_class_ids(user)))
        .order_by(SchoolClass.grade, SchoolClass.section)
    ).all()
    names = {row.id: f"{row.grade}-{row.section}" for row in classes}
    scores = [score for class_id in names for score in services.class_risk(db, user, class_id)]
    flagged = sorted((s for s in scores if s.flagged), key=lambda s: -s.score)
    ids = [score.student_id for score in flagged]
    students = {row.id: row for row in db.scalars(scope.students(user).where(Student.id.in_(ids)))}
    last_day = last_marked_day(db, user)
    attendance, exams = _attendance(db, user, ids, last_day), _exams(db, user, ids)
    days = sorted({day for one in attendance.values() for day in one})
    weeks = sorted({day - dt.timedelta(days=day.weekday()) for day in days})[-WEEKS:]
    return BellOut(
        classes=list(names.values()),
        students_scored=len(scores),
        last_school_day=last_day,
        note=scores[0].note if scores else None,
        data_label=scores[0].data_label if scores else None,
        model_version=scores[0].model_version if scores else None,
        students=[
            BellStudent(
                student_id=score.student_id,
                full_name=students[score.student_id].full_name,
                roll_no=students[score.student_id].roll_no,
                class_name=names[students[score.student_id].class_id],
                score=score.score,
                reasons=score.signals,
                absent_last_day=attendance[score.student_id].get(last_day) is False,
                attendance=attendance_trend(attendance[score.student_id], weeks),
                marks=marks_trend(exams[score.student_id]),
            )
            for score in flagged
        ],
    )
