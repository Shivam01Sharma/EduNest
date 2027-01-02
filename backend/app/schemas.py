import datetime as dt
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.models import AttendanceStatus, Audience, Level, Role


class Out(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class In(BaseModel):
    model_config = ConfigDict(extra="forbid")


def text(limit: int):
    return Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=limit)]


class LoginIn(In):
    email: str = Field(max_length=254, description="An email, or a login name like neem-0142")
    password: str = Field(max_length=200)


class MeOut(Out):
    user_id: int
    school_id: int
    role: Role
    full_name: str
    email: str | None
    level: Level | None
    login_name: str
    must_change_password: bool
    is_fixed: bool


class SchoolOut(Out):
    id: int
    name: str
    city: str
    is_demo: bool
    logo_version: int


class UserOut(Out):
    id: int
    full_name: str
    email: str | None
    login_name: str
    role: Role
    level: Level | None
    is_active: bool
    must_change_password: bool
    is_fixed: bool


class ClassOut(Out):
    id: int
    grade: int
    section: str
    academic_year: str
    class_teacher_id: int | None
    class_teacher: str | None = None


class SubjectOut(Out):
    id: int
    code: str
    name: str
    department_id: int | None


class StudentOut(Out):
    id: int
    class_id: int
    admission_no: str
    roll_no: int
    full_name: str


class ParentLinkOut(Out):
    parent_id: int
    student_id: int


class AssignmentOut(Out):
    teacher_id: int
    class_id: int
    subject_id: int


class AttendanceOut(Out):
    student_id: int
    day: dt.date
    status: AttendanceStatus


class AttendanceSummary(BaseModel):
    present: int
    late: int
    absent: int
    attended_percent: float | None


class StudentAttendanceOut(BaseModel):
    summary: AttendanceSummary
    records: list[AttendanceOut]


class AttendanceEntry(In):
    student_id: int
    status: AttendanceStatus


class AttendanceIn(In):
    day: dt.date
    entries: list[AttendanceEntry] = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def one_entry_per_student(self):
        if len({e.student_id for e in self.entries}) != len(self.entries):
            raise ValueError("Each student can appear only once")
        return self


class ResultOut(Out):
    student_id: int
    subject_id: int
    exam_name: str
    exam_date: dt.date
    marks: float
    max_marks: int


class ResultIn(In):
    student_id: int
    subject_id: int
    exam_name: text(80)
    exam_date: dt.date
    marks: float = Field(ge=0, multiple_of=0.5)
    max_marks: int = Field(gt=0, le=1000)

    @model_validator(mode="after")
    def marks_within_maximum(self):
        if self.marks > self.max_marks:
            raise ValueError("marks cannot be more than max_marks")
        return self


class SlotOut(Out):
    class_id: int
    subject_id: int
    subject_name: str
    teacher_name: str
    weekday: int
    period: int
    starts_at: dt.time
    ends_at: dt.time


class NoticeOut(Out):
    id: int
    title: str
    body: str
    audience: Audience
    class_id: int | None
    published_on: dt.date
    replaces_id: int | None
    is_demo: bool


class NoticeIndexOut(Out):
    notice_id: int
    parts: int = Field(description="Searchable parts. 0 means that answers cannot use it")
    replaced_by: int | None = Field(description="Answers leave out a replaced notice")


class NoticeIn(In):
    title: text(200)
    body: text(20000)
    audience: Audience
    class_id: int | None = None
    replaces_id: int | None = None

    @field_validator("title", "body", mode="before")
    @classmethod
    def no_null_characters(cls, value):
        """PostgreSQL cannot store them."""
        return value.replace("\x00", "") if isinstance(value, str) else value


class AskIn(In):
    question: text(500)


class SourceOut(Out):
    notice_id: int
    title: str
    published_on: dt.date
    quote: str
    start: int
    end: int


class AskOut(Out):
    found: bool
    answer: str
    sources: list[SourceOut]


class AssistantIn(In):
    question: text(500)
    chat_id: int | None = None


class ChatOut(Out):
    id: int
    created_at: dt.datetime


class ChatMessageOut(Out):
    question: str
    answer: str
    outcome: str
    created_at: dt.datetime


class RiskOut(BaseModel):
    student_id: int
    score: float = Field(description="0 to 1. Shown to staff only, never to parents.")
    flagged: bool
    signals: list[str]
    as_of_day: int
    model_version: str
    is_demo: bool
    data_label: str
    note: str


class TrendPoint(BaseModel):
    label: str
    percent: float | None


class TrendOut(BaseModel):
    points: list[TrendPoint]
    direction: Literal["rising", "steady", "falling"] | None
    change: float | None = Field(description="Percentage points")


class LastDayOut(BaseModel):
    day: dt.date | None = Field(description="Empty if nothing has been marked")


class BellStudent(BaseModel):
    student_id: int
    full_name: str
    roll_no: int
    class_name: str
    score: float
    reasons: list[str]
    absent_last_day: bool
    attendance: TrendOut
    marks: TrendOut


class BellOut(BaseModel):
    """Staff only. Parents get 403 before anything is looked up."""

    classes: list[str]
    students_scored: int
    last_school_day: dt.date | None
    note: str | None
    data_label: str | None
    model_version: str | None
    students: list[BellStudent]


class WallQuestion(BaseModel):
    key: str
    text: str


class WallAttack(BaseModel):
    key: str
    title: str
    idea: str
    layer: Literal["API", "Database"]


class WallOut(BaseModel):
    home: SchoolOut
    other: SchoolOut
    questions: list[WallQuestion]
    attacks: list[WallAttack]


class WallSentence(BaseModel):
    text: str
    differs: bool  # not in the other school's notice


class WallNoticeOut(BaseModel):
    title: str
    published_on: dt.date
    sentences: list[WallSentence]


class WallQuestionOut(BaseModel):
    question: str
    home: WallNoticeOut | None
    other: WallNoticeOut | None


class WallControlOut(BaseModel):
    """The same request by someone who may make it, to show that the target is real."""

    asked_by: str
    result: str


class WallAttackOut(BaseModel):
    key: str
    blocked: bool
    asked_by: str
    sent: str
    status: int | None  # no HTTP status for a database attack
    reply: str
    meaning: str
    control: WallControlOut
