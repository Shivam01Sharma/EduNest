"""What goes in and out when the admin builds the school: people, classes, timetable, settings."""

import datetime as dt
import re
import unicodedata
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field, field_validator, model_validator

from app.models import Level, Role
from app.schemas import In, Out, text


def person_name(value: str) -> str:
    """Letters of any language. Never starts with a sign, so a spreadsheet cannot run it."""
    value = " ".join(value.split())
    if not 2 <= len(value) <= 120:
        raise ValueError("Write a name with 2 to 120 letters")
    good = all(unicodedata.category(c)[0] in "LM" or c in " .'\u2019-\u200c\u200d" for c in value)
    if not good or not value[0].isalpha():
        raise ValueError("A name can have letters, spaces, dots, hyphens and apostrophes")
    return value


def clean_email(value: str | None) -> str | None:
    value = (value or "").strip().lower()
    if not value:
        return None
    if len(value) > 254 or not re.fullmatch(r"[^\s@,;<>=]+@[^\s@,;<>]+\.[^\s@,;<>]+", value):
        raise ValueError("This is not a complete email address")
    return value


def admission(value: str | None) -> str | None:
    value = (value or "").strip()
    if not value:
        return None
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9/.-]{0,19}", value):
        raise ValueError("An admission number has up to 20 letters, digits, dots, / or -")
    return value


def school_year(value: str) -> str:
    found = re.fullmatch(r"(20\d\d)-(\d\d)", value)
    if not found or (int(found[1]) + 1) % 100 != int(found[2]):
        raise ValueError("Write the school year like 2026-27")
    return value


Name = Annotated[str, AfterValidator(person_name)]
Email = Annotated[str | None, AfterValidator(clean_email)]
Admission = Annotated[str | None, AfterValidator(admission)]
Roll = Annotated[int, Field(ge=1, le=999)]
Kind = Literal["student", "teacher", "parent", "admin"]


class PersonIn(In):
    kind: Kind
    full_name: Name
    email: Email = None
    level: Level | None = None
    class_id: int | None = None
    roll_no: Roll | None = None
    admission_no: Admission = None
    child_ids: list[int] = Field(default=[], max_length=20)

    @model_validator(mode="after")
    def fits_the_kind(self):
        if self.kind == "student" and self.class_id is None:
            raise ValueError("Choose a class for the student")
        if self.level and self.kind != "teacher":
            raise ValueError("Only a teacher can have a level")
        return self


class IdSlip(BaseModel):
    """The starting password is in this answer only. Nobody can read it again."""

    id: int
    kind: Kind
    full_name: str
    login_name: str
    starting_password: str | None = Field(description="Empty for students until their login opens")


class UserChange(In):
    full_name: Name
    email: Email = None
    level: Level | None = None


class StudentChange(In):
    full_name: Name
    class_id: int
    roll_no: Roll | None = None
    admission_no: Admission = None


class ActiveIn(In):
    is_active: bool


class ChildrenIn(In):
    student_ids: list[int] = Field(max_length=20)


class StudentRow(Out):
    id: int
    class_id: int
    admission_no: str
    roll_no: int
    full_name: str
    login_name: str
    is_active: bool


class IdUse(BaseModel):
    staff_used: int
    staff_limit: int
    student_used: int
    student_limit: int


class ImportIn(In):
    kind: Literal["student", "teacher", "parent"]
    text: str = Field(max_length=200_000)
    save: bool = False


class ImportRow(BaseModel):
    line: int
    cells: list[str]
    error: str | None


class ImportOut(BaseModel):
    columns: list[str]
    rows: list[ImportRow]
    problem: str | None = Field(default=None, description="Something is wrong with the whole file")
    saved: bool = False
    slips: list[IdSlip] = []


class PasswordIn(In):
    current: str = Field(max_length=200)
    new: str = Field(min_length=10, max_length=200)


class ClassIn(In):
    grade: int = Field(ge=1, le=12)
    section: str = Field(pattern=r"^[A-Za-z0-9]{1,5}$")
    class_teacher_id: int | None = None

    @field_validator("section")
    @classmethod
    def capital(cls, value: str) -> str:
        return value.upper()


class SubjectIn(In):
    code: str = Field(pattern=r"^[A-Za-z0-9]{2,10}$")
    name: text(80)
    department_id: int | None = None

    @field_validator("code")
    @classmethod
    def capital(cls, value: str) -> str:
        return value.upper()


class DepartmentIn(In):
    name: text(80)
    head_id: int | None = None


class DepartmentOut(Out):
    id: int
    name: str
    head_id: int | None


class TeacherIn(In):
    teacher_id: int | None


class ClassSubject(Out):
    subject_id: int
    subject_name: str
    teacher_id: int
    teacher_name: str


class ClassTeachers(BaseModel):
    class_teacher: str | None
    subjects: list[ClassSubject]


class Period(In, Out):
    period: int = Field(ge=1, le=12)
    starts_at: dt.time
    ends_at: dt.time


class SettingsIn(In):
    academic_year: Annotated[str, AfterValidator(school_year)]
    week_days: Literal[5, 6]
    periods: list[Period] = Field(max_length=12)

    @model_validator(mode="after")
    def one_after_the_other(self):
        before = None
        for number, one in enumerate(self.periods, 1):
            if one.period != number:
                raise ValueError("Number the periods 1, 2, 3 and so on")
            if one.starts_at >= one.ends_at:
                raise ValueError(f"Period {number} must end after it starts")
            if before and one.starts_at < before:
                raise ValueError(f"Period {number} starts before period {number - 1} ends")
            before = one.ends_at
        return self


class SettingsOut(BaseModel):
    academic_year: str
    week_days: int
    logo_version: int
    periods: list[Period]


class SetupOut(BaseModel):
    classes: int
    subjects: int
    teachers: int
    students: int
    lessons: int


class LessonIn(In):
    subject_id: int
    teacher_id: int


class Lesson(Out):
    class_id: int
    subject_id: int
    teacher_id: int
    weekday: int
    period: int


class SubstitutionIn(In):
    day: dt.date
    class_id: int
    period: int
    substitute_id: int


class SubstitutionOut(Out):
    id: int
    day: dt.date
    period: int
    class_id: int
    subject_id: int
    absent_id: int
    substitute_id: int


class ChangeOut(Out):
    id: int
    at: dt.datetime
    user_id: int
    who: str
    role: Role
    kind: str
    what: str
