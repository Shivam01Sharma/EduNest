"""The assistant's tools. All of them only read.

Who is asking comes from the session. Names are looked up only among the students and classes this
user may see (app/scope.py), so another person's name finds nothing. The data comes from
app/services.py, the same functions the REST API uses. There is no free-form SQL.
"""

import datetime as dt
import re
from dataclasses import dataclass, field

from fastapi import HTTPException
from langchain_core.embeddings import Embeddings
from sqlalchemy import Select, select
from sqlalchemy.orm import Session

from app import scope, services
from app.agent.plan import Need, dates
from app.config import get_settings
from app.models import Role, SchoolClass, Student, Subject
from app.rag.embedding import Reranker
from app.rag.search import Hit, search
from app.security import Identity

ROUTES = {
    "search_notices": "notices",
    "attendance": "records",
    "results": "records",
    "timetable": "records",
    "class_attendance": "records",
    "student_risk": "risk",
    "class_risk": "risk",
}
STAFF_ONLY = {"class_attendance", "student_risk", "class_risk"}
MAX_OPTIONS = 6
DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
ALIASES = {
    **{"maths": "mathematics", "math": "mathematics", "sst": "social science"},
    **{
        "social studies": "social science",
        "computer": "computer science",
        "cs": "computer science",
    },
}


class AskBack(Exception):
    """The user has to choose or say more. name is a text in app/agent/replies.py."""

    def __init__(self, name: str, options: list[str] | None = None) -> None:
        super().__init__(name)
        self.name, self.options = name, options or []


class Refused(Exception):
    def __init__(self, name: str) -> None:
        super().__init__(name)
        self.name = name


@dataclass(frozen=True)
class Context:
    """Fixed before the model is asked anything."""

    db: Session
    user: Identity
    embedder: Embeddings
    today: dt.date
    reranker: Reranker | None = None


@dataclass
class Result:
    tool: str
    args: dict
    data: dict  # the raw record: given to the answer model, shown to the user and logged
    missing: str | None = None  # why nothing was found: a text in app/agent/replies.py
    hits: list[Hit] = field(default_factory=list)
    about: str = ""  # what the notices should tell, fixed before they are read
    people: frozenset[str] = frozenset()  # whose thing it is, if the message says so

    @property
    def route(self) -> str:
        return ROUTES[self.tool]


def check_allowed(user: Identity, needs: list[Need]) -> None:
    """Before any lookup, so the reply says nothing about the student."""
    if user.role is Role.parent:
        if any(ROUTES[need.tool] == "risk" for need in needs):
            raise Refused("risk_for_parent")
        if any(need.tool in STAFF_ONLY for need in needs):
            raise Refused("not_allowed")


def class_name(row: SchoolClass) -> str:
    return f"{row.grade}-{row.section}"


def _classes(ctx: Context) -> dict[int, str]:
    rows = ctx.db.scalars(scope.classes(ctx.user).order_by(SchoolClass.grade, SchoolClass.section))
    return {row.id: class_name(row) for row in rows}


def _pairs(ctx: Context, query: Select) -> dict:
    return {key: value for key, value in ctx.db.execute(query)}


def _words(name: str) -> list[str]:
    return re.findall(r"[^\W\d_]+", name.casefold())


def _wanted_class(text: str | None) -> str | None:
    """ "class 9 a" and "9A" become "9-A"."""
    found = re.search(r"(\d{1,2})\W*([A-Za-z])\b", text or "")
    return f"{int(found[1])}-{found[2].upper()}" if found else None


def _person(row: Student, classes: dict[int, str]) -> dict:
    return {"student_id": row.id, "name": row.full_name, "class_name": classes[row.class_id]}


def _options(rows: list[Student], classes: dict[int, str]) -> list[str]:
    """Name and class, and the roll number where two students share both."""
    labels = [(row.full_name, classes[row.class_id]) for row in rows]
    return [
        f"{name} ({place}, roll number {row.roll_no})"
        if labels.count((name, place)) > 1
        else f"{name} ({place})"
        for row, (name, place) in zip(rows, labels, strict=True)
    ]


def _short(number: float) -> float | int:
    """18 instead of 18.0"""
    return int(number) if number == int(number) else number


def find_student(ctx: Context, need: Need) -> dict | None:
    classes, wanted = _classes(ctx), _wanted_class(need.class_name)
    rows = ctx.db.scalars(
        scope.students(ctx.user).order_by(Student.class_id, Student.roll_no)
    ).all()
    asked = _words(need.student or "")
    if not asked and ctx.user.role is not Role.parent:
        raise AskBack("name_student")
    fits = [row for row in rows if set(asked) <= set(_words(row.full_name))]
    if need.roll_no:
        fits = [row for row in fits if row.roll_no == need.roll_no]
    if wanted:
        fits = [row for row in fits if classes[row.class_id] == wanted]
    if len(fits) > 1:
        if len(fits) > MAX_OPTIONS:
            raise AskBack("name_student")
        raise AskBack("which_student", _options(fits, classes))
    return _person(fits[0], classes) if fits else None


def find_class(ctx: Context, need: Need) -> tuple[dict | None, dict | None]:
    """The class, and the student it was found through, if the user asked about a student."""
    classes, wanted = _classes(ctx), _wanted_class(need.class_name)
    student = None
    if need.student or (ctx.user.role is Role.parent and not wanted):
        student = find_student(ctx, need)
        if student is None:
            return None, None
        wanted = student["class_name"]
    if wanted is None:
        if len(classes) != 1:
            raise AskBack("which_class", list(classes.values()))
        wanted = next(iter(classes.values()))
    ids = [class_id for class_id, name in classes.items() if name == wanted]
    return ({"class_id": ids[0], "class_name": wanted} if ids else None), student


def _time(value: dt.time) -> str:
    return f"{value.hour % 12 or 12}:{value.minute:02d} {'am' if value.hour < 12 else 'pm'}"


def attendance(ctx: Context, need: Need) -> Result:
    student = find_student(ctx, need)
    if student is None:
        return Result("attendance", {}, {}, "no_student")
    start, end = dates(need, ctx.today)
    args = {"student_id": student["student_id"], "start": start, "end": end}
    found = services.student_attendance(ctx.db, ctx.user, student["student_id"], start, end)
    if not found.records:
        return Result("attendance", args, {"student": student}, "no_records")
    days = {
        status: [r.day.isoformat() for r in found.records if r.status == status]
        for status in ("absent", "late")
    }
    data = {
        "student": student,
        "first_day": found.records[0].day.isoformat(),
        "last_day": found.records[-1].day.isoformat(),
        "school_days": len(found.records),
        "days_present": found.summary.present,
        "days_late": found.summary.late,
        "days_absent": found.summary.absent,
        "attended_percent": found.summary.attended_percent,
        "absent_on": days["absent"],
        "late_on": days["late"],
    }
    return Result("attendance", args, data)


def _subject(ctx: Context, text: str | None) -> tuple[int, str] | None:
    if not text:
        return None
    asked = ALIASES.get(text.casefold().strip(), text.casefold().strip())
    rows = ctx.db.scalars(select(Subject).where(Subject.school_id == ctx.user.school_id))
    return next(((r.id, r.name) for r in rows if r.name.casefold() == asked), (0, text))


def results(ctx: Context, need: Need) -> Result:
    student = find_student(ctx, need)
    if student is None:
        return Result("results", {}, {}, "no_student")
    subject = _subject(ctx, need.subject)
    names = _pairs(
        ctx, select(Subject.id, Subject.name).where(Subject.school_id == ctx.user.school_id)
    )
    args = {"student_id": student["student_id"], "subject": need.subject, "exam": need.exam}

    def key(text: str) -> str:
        return re.sub(r"\W", "", text.casefold())

    rows = [
        {
            "exam": row.exam_name,
            "exam_date": row.exam_date.isoformat(),
            "subject": names[row.subject_id],
            "marks": _short(row.marks),
            "max_marks": row.max_marks,
            "percent": _short(round(100 * row.marks / row.max_marks, 1)),
        }
        for row in services.student_results(ctx.db, ctx.user, student["student_id"])
        if (subject is None or row.subject_id == subject[0])
        and (not need.exam or key(row.exam_name) == key(need.exam))
    ]
    if not rows:
        return Result("results", args, {"student": student}, "no_records")
    data: dict = {"student": student, "results": rows}
    if not services.sees_all_results(ctx.db, ctx.user, student["student_id"]):
        # A lowest or highest subject would be wrong when some subjects are left out.
        data["left_out"] = "Other subjects, which this teacher may not see"
    elif subject is None:
        data["by_exam"] = [_extremes(exam, rows) for exam in dict.fromkeys(r["exam"] for r in rows)]
    return Result("results", args, data)


def _extremes(exam: str, rows: list[dict]) -> dict:
    marks = [(row["marks"], row["subject"]) for row in rows if row["exam"] == exam]
    low, high = min(marks)[0], max(marks)[0]
    return {
        "exam": exam,
        "lowest_subjects": [subject for value, subject in marks if value == low],
        "highest_subjects": [subject for value, subject in marks if value == high],
    }


def timetable(ctx: Context, need: Need) -> Result:
    found, student = find_class(ctx, need)
    if found is None:
        return Result("timetable", {}, {}, "no_student" if need.student else "no_class")
    subject = _subject(ctx, need.subject)
    args = {"class_id": found["class_id"], "weekday": need.weekday, "subject": need.subject}
    lessons = [
        {
            "weekday": DAYS[slot.weekday - 1],
            "period": slot.period,
            "starts_at": _time(slot.starts_at),
            "ends_at": _time(slot.ends_at),
            "subject": slot.subject_name,
            "teacher": slot.teacher_name,
        }
        for slot in services.class_timetable(ctx.db, ctx.user, found["class_id"])
        if (not need.weekday or DAYS[slot.weekday - 1] == need.weekday)
        and (subject is None or slot.subject_id == subject[0])
    ]
    # With the child's name, the lessons are plainly that child's lessons.
    data = ({"student": student} if student else {}) | {"class": found}
    if not lessons:
        return Result("timetable", args, data, "no_records")
    return Result("timetable", args, data | {"lessons": lessons})


def class_attendance(ctx: Context, need: Need) -> Result:
    found, _ = find_class(ctx, need)
    if found is None:
        return Result("class_attendance", {}, {}, "no_class")
    start, end = dates(need, ctx.today)
    if start is None or start != end:
        raise AskBack("which_day")
    args = {"class_id": found["class_id"], "day": start}
    names = _pairs(
        ctx,
        scope.students(ctx.user)
        .where(Student.class_id == found["class_id"])
        .with_only_columns(Student.id, Student.full_name),
    )
    rows = services.class_attendance(ctx.db, ctx.user, found["class_id"], start)
    if not rows:
        return Result("class_attendance", args, {"class": found}, "no_records")

    def listed(status: str) -> list[dict]:
        return [
            {"student_id": row.student_id, "name": names[row.student_id]}
            for row in rows
            if row.status == status
        ]

    absent, late = listed("absent"), listed("late")
    data = {
        "class": found,
        "day": start.isoformat(),
        "students_in_class": len(rows),
        "students_absent": len(absent),
        "students_late": len(late),
        "absent": absent,
        "late": late,
    }
    return Result("class_attendance", args, data)


def _may_see_risk(ctx: Context, student_id: int) -> bool:
    own = scope.attendance_students(ctx.user).where(Student.id == student_id)
    return ctx.db.scalar(own) is not None


def student_risk(ctx: Context, need: Need) -> Result:
    student = find_student(ctx, need)
    if student is None:
        return Result("student_risk", {}, {}, "no_student")
    args = {"student_id": student["student_id"]}
    try:
        found = services.student_risk(ctx.db, ctx.user, student["student_id"])
    except HTTPException as error:
        if error.status_code != 404 or not _may_see_risk(ctx, student["student_id"]):
            raise
        return Result("student_risk", args, {"student": student}, "no_records")
    data = {"student": student, **found.model_dump(exclude={"student_id"})}
    return Result("student_risk", args, data)


def class_risk(ctx: Context, need: Need) -> Result:
    found, _ = find_class(ctx, need)
    if found is None:
        return Result("class_risk", {}, {}, "no_class")
    args = {"class_id": found["class_id"]}
    scores = services.class_risk(ctx.db, ctx.user, found["class_id"])
    if not scores:
        return Result("class_risk", args, {"class": found}, "no_records")
    names = _pairs(ctx, scope.students(ctx.user).with_only_columns(Student.id, Student.full_name))
    data = {
        "class": found,
        "students_with_a_score": len(scores),
        "students_flagged": sum(score.flagged for score in scores),
        "highest_first": [
            {
                "student_id": score.student_id,
                "name": names[score.student_id],
                "score": score.score,
                "flagged": score.flagged,
            }
            for score in scores
        ],
        "model_version": scores[0].model_version,
        "is_demo": scores[0].is_demo,
        "note": scores[0].note,
    }
    return Result("class_risk", args, data)


def search_notices(ctx: Context, need: Need, question: str) -> Result:
    query = (need.query or "").strip()[:500] or question
    mode = get_settings().search_mode
    hits = search(ctx.db, ctx.user, query, ctx.embedder, ctx.reranker, mode)
    found = [{"notice_id": hit.notice_id, "title": hit.title} for hit in hits]
    data = {"notices": found}
    args = {"query": query, "asked_about": need.asked_about}
    missing = None if hits else "no_notice"
    about, people = need.asked_about or query, frozenset(need.people)
    return Result("search_notices", args, data, missing, hits, about, people)


RECORD_TOOLS = {
    "attendance": attendance,
    "results": results,
    "timetable": timetable,
    "class_attendance": class_attendance,
    "student_risk": student_risk,
    "class_risk": class_risk,
}


def use(ctx: Context, need: Need, question: str) -> Result:
    if need.tool == "search_notices":
        return search_notices(ctx, need, question)
    try:
        return RECORD_TOOLS[need.tool](ctx, need)
    except HTTPException as error:
        # In the list of this user, but this kind of record is not for them: a head of department
        # or a substitute who asks about attendance or risk.
        if error.status_code != 404:
            raise
        raise Refused("not_allowed") from error
