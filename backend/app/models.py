"""Tables. Every school-owned row has school_id, and links between school-owned rows use
(school_id, id) foreign keys, so a row can never point at another school's row."""

import datetime as dt
import enum

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint,
    Computed,
    DateTime,
    Enum,
    ForeignKey,
    ForeignKeyConstraint,
    Identity,
    Index,
    LargeBinary,
    MetaData,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Role(enum.StrEnum):
    admin = "admin"
    teacher = "teacher"
    parent = "parent"


class Level(enum.StrEnum):
    """Levels that are given to a teacher login. Head of department, class teacher and subject
    teacher are not written here: they come from departments, classes and assignments."""

    principal = "principal"
    vice_principal = "vice_principal"


class AttendanceStatus(enum.StrEnum):
    present = "present"
    absent = "absent"
    late = "late"


class Audience(enum.StrEnum):
    all = "all"
    teachers = "teachers"
    parents = "parents"


def text_enum(kind: type[enum.StrEnum]) -> Enum:
    return Enum(kind, native_enum=False, create_constraint=True, length=20, name=kind.__name__)


class Base(DeclarativeBase):
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(table_name)s_%(column_0_N_name)s",
            "uq": "uq_%(table_name)s_%(column_0_N_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_N_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


class School(Base):
    __tablename__ = "schools"
    __table_args__ = (
        CheckConstraint("code ~ '^[a-z][a-z0-9]{1,11}$'", name="code_format"),
        CheckConstraint("staff_limit >= 0 AND student_limit >= 0", name="limits_positive"),
        CheckConstraint("week_days IN (5, 6)", name="week_days"),
    )

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    slug: Mapped[str] = mapped_column(String(50), unique=True)
    city: Mapped[str] = mapped_column(String(100))
    is_demo: Mapped[bool] = mapped_column(default=False)
    code: Mapped[str] = mapped_column(String(12), unique=True)  # the start of every login name
    next_login_no: Mapped[int] = mapped_column(server_default="1")
    # Active IDs. A trigger on users and students enforces both limits.
    staff_limit: Mapped[int] = mapped_column(server_default="50")
    student_limit: Mapped[int] = mapped_column(server_default="500")
    academic_year: Mapped[str] = mapped_column(String(9), server_default="2026-27")
    week_days: Mapped[int] = mapped_column(server_default="5")  # 5, or 6 with Saturday
    logo_version: Mapped[int] = mapped_column(server_default="0")  # 0 = no logo


class SchoolOwned(Base):
    """Base for every row that belongs to one school."""

    __abstract__ = True

    id: Mapped[int] = mapped_column(Identity(), primary_key=True, sort_order=-2)
    school_id: Mapped[int] = mapped_column(
        ForeignKey("schools.id", ondelete="CASCADE"), index=True, sort_order=-1
    )


def same_school(column: str, table: str) -> ForeignKeyConstraint:
    return ForeignKeyConstraint(
        ["school_id", column], [f"{table}.school_id", f"{table}.id"], ondelete="CASCADE"
    )


class User(SchoolOwned):
    __tablename__ = "users"
    __table_args__ = (
        UniqueConstraint("school_id", "id"),
        CheckConstraint("email = lower(email)", name="email_lowercase"),
        CheckConstraint("level IS NULL OR role = 'teacher'", name="level_of_teacher"),
    )

    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    login_name: Mapped[str] = mapped_column(String(24), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(120))
    role: Mapped[Role] = mapped_column(text_enum(Role))
    is_active: Mapped[bool] = mapped_column(default=True)
    level: Mapped[Level | None] = mapped_column(text_enum(Level))
    must_change_password: Mapped[bool] = mapped_column(server_default="false")
    is_fixed: Mapped[bool] = mapped_column(server_default="false")  # a one-click demo account


class UserSession(SchoolOwned):
    __tablename__ = "user_sessions"
    __table_args__ = (same_school("user_id", "users"),)

    user_id: Mapped[int] = mapped_column(index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    expires_at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True))


class SchoolClass(SchoolOwned):
    __tablename__ = "classes"
    __table_args__ = (
        UniqueConstraint("school_id", "id"),
        UniqueConstraint("school_id", "academic_year", "grade", "section"),
        ForeignKeyConstraint(
            ["school_id", "class_teacher_id"],
            ["users.school_id", "users.id"],
            ondelete="SET NULL (class_teacher_id)",
        ),
    )

    grade: Mapped[int]
    section: Mapped[str] = mapped_column(String(5))
    academic_year: Mapped[str] = mapped_column(String(9))
    class_teacher_id: Mapped[int | None]


class Department(SchoolOwned):
    __tablename__ = "departments"
    __table_args__ = (
        UniqueConstraint("school_id", "id"),
        UniqueConstraint("school_id", "name"),
        ForeignKeyConstraint(
            ["school_id", "head_id"],
            ["users.school_id", "users.id"],
            ondelete="SET NULL (head_id)",
        ),
    )

    name: Mapped[str] = mapped_column(String(80))
    head_id: Mapped[int | None]


class Subject(SchoolOwned):
    __tablename__ = "subjects"
    __table_args__ = (
        UniqueConstraint("school_id", "id"),
        UniqueConstraint("school_id", "code"),
        ForeignKeyConstraint(
            ["school_id", "department_id"],
            ["departments.school_id", "departments.id"],
            ondelete="SET NULL (department_id)",
        ),
    )

    code: Mapped[str] = mapped_column(String(10))
    name: Mapped[str] = mapped_column(String(80))
    department_id: Mapped[int | None]


class Student(SchoolOwned):
    __tablename__ = "students"
    __table_args__ = (
        UniqueConstraint("school_id", "id"),
        UniqueConstraint("school_id", "admission_no"),
        UniqueConstraint("class_id", "roll_no"),
        same_school("class_id", "classes"),
    )

    class_id: Mapped[int]
    admission_no: Mapped[str] = mapped_column(String(20))
    roll_no: Mapped[int]
    full_name: Mapped[str] = mapped_column(String(120))
    login_name: Mapped[str] = mapped_column(String(24), unique=True)  # for the student login (P8)
    is_active: Mapped[bool] = mapped_column(server_default="true")


class ParentLink(SchoolOwned):
    __tablename__ = "parent_links"
    __table_args__ = (
        UniqueConstraint("parent_id", "student_id"),
        same_school("parent_id", "users"),
        same_school("student_id", "students"),
    )

    parent_id: Mapped[int]
    student_id: Mapped[int] = mapped_column(index=True)


class TeacherAssignment(SchoolOwned):
    __tablename__ = "teacher_assignments"
    __table_args__ = (
        UniqueConstraint("teacher_id", "class_id", "subject_id"),
        same_school("teacher_id", "users"),
        same_school("class_id", "classes"),
        same_school("subject_id", "subjects"),
    )

    teacher_id: Mapped[int]
    class_id: Mapped[int] = mapped_column(index=True)
    subject_id: Mapped[int]


class Attendance(SchoolOwned):
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("student_id", "day"),
        same_school("student_id", "students"),
    )

    student_id: Mapped[int]
    day: Mapped[dt.date]
    status: Mapped[AttendanceStatus] = mapped_column(text_enum(AttendanceStatus))


class ExamResult(SchoolOwned):
    __tablename__ = "exam_results"
    __table_args__ = (
        UniqueConstraint("student_id", "subject_id", "exam_name"),
        CheckConstraint("max_marks > 0 AND marks >= 0 AND marks <= max_marks", name="marks_range"),
        same_school("student_id", "students"),
        same_school("subject_id", "subjects"),
    )

    student_id: Mapped[int]
    subject_id: Mapped[int]
    exam_name: Mapped[str] = mapped_column(String(80))
    exam_date: Mapped[dt.date]
    marks: Mapped[float] = mapped_column(Numeric(5, 1, asdecimal=False))
    max_marks: Mapped[int]


class TimetableSlot(SchoolOwned):
    __tablename__ = "timetable_slots"
    __table_args__ = (
        UniqueConstraint("class_id", "weekday", "period"),
        UniqueConstraint("teacher_id", "weekday", "period"),
        CheckConstraint("weekday BETWEEN 1 AND 7", name="weekday_iso"),
        CheckConstraint("starts_at < ends_at", name="time_order"),
        same_school("class_id", "classes"),
        same_school("subject_id", "subjects"),
        same_school("teacher_id", "users"),
    )

    class_id: Mapped[int]
    subject_id: Mapped[int]
    teacher_id: Mapped[int]
    weekday: Mapped[int]
    period: Mapped[int]
    starts_at: Mapped[dt.time]
    ends_at: Mapped[dt.time]


class SchoolPeriod(SchoolOwned):
    """The bell times of the school. Lessons keep the same times as their period."""

    __tablename__ = "school_periods"
    __table_args__ = (
        UniqueConstraint("school_id", "period"),
        CheckConstraint("period BETWEEN 1 AND 12", name="period_range"),
        CheckConstraint("starts_at < ends_at", name="time_order"),
    )

    period: Mapped[int]
    starts_at: Mapped[dt.time]
    ends_at: Mapped[dt.time]


class SchoolLogo(SchoolOwned):
    """A small PNG that our own code has drawn again from the uploaded picture."""

    __tablename__ = "school_logos"
    __table_args__ = (UniqueConstraint("school_id"),)

    png: Mapped[bytes] = mapped_column(LargeBinary)


class Substitution(SchoolOwned):
    """One lesson on one day, given by another teacher. It opens the class for that day only."""

    __tablename__ = "substitutions"
    __table_args__ = (
        UniqueConstraint("class_id", "day", "period"),
        UniqueConstraint("substitute_id", "day", "period"),
        CheckConstraint("substitute_id <> absent_id", name="two_teachers"),
        same_school("class_id", "classes"),
        same_school("subject_id", "subjects"),
        same_school("absent_id", "users"),
        same_school("substitute_id", "users"),
    )

    day: Mapped[dt.date]
    period: Mapped[int]
    class_id: Mapped[int]
    subject_id: Mapped[int]
    absent_id: Mapped[int]
    substitute_id: Mapped[int]


class Change(SchoolOwned):
    """History: who changed what and when. The API can add lines, never change or delete them."""

    __tablename__ = "changes"
    __table_args__ = (same_school("user_id", "users"), Index(None, "school_id", "at"))

    user_id: Mapped[int]
    at: Mapped[dt.datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    kind: Mapped[str] = mapped_column(String(20))
    what: Mapped[str] = mapped_column(String(300))


class Notice(SchoolOwned):
    __tablename__ = "notices"
    __table_args__ = (
        same_school("class_id", "classes"),
        UniqueConstraint("school_id", "id"),
        UniqueConstraint("replaces_id"),
        CheckConstraint("replaces_id <> id", name="not_itself"),
        # Deleting a notice must clear only replaces_id, never school_id.
        ForeignKeyConstraint(
            ["school_id", "replaces_id"],
            ["notices.school_id", "notices.id"],
            ondelete="SET NULL (replaces_id)",
        ),
        Index(None, "school_id", "published_on"),
    )

    title: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    audience: Mapped[Audience] = mapped_column(text_enum(Audience))
    class_id: Mapped[int | None]  # empty = whole school
    published_on: Mapped[dt.date]
    replaces_id: Mapped[int | None]  # the older notice that this one makes invalid
    is_demo: Mapped[bool] = mapped_column(default=False)


class NoticeChunk(SchoolOwned):
    """A searchable part of a notice. There is no vector index on purpose: see app/rag/search.py."""

    __tablename__ = "notice_chunks"
    __table_args__ = (
        UniqueConstraint("notice_id", "position"),
        same_school("notice_id", "notices"),
        Index(None, "words", postgresql_using="gin"),
    )

    notice_id: Mapped[int]
    position: Mapped[int]
    title: Mapped[str] = mapped_column(String(200))
    content: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float]] = mapped_column(Vector(384))
    words: Mapped[str] = mapped_column(
        TSVECTOR, Computed("to_tsvector('english', title || ' ' || content)", persisted=True)
    )


class RiskRecord(SchoolOwned):
    """Model features for one student. The score itself is never stored."""

    __tablename__ = "risk_records"
    __table_args__ = (
        UniqueConstraint("student_id"),
        same_school("student_id", "students"),
    )

    student_id: Mapped[int]
    as_of_day: Mapped[int]  # days since the start of the course
    features: Mapped[dict[str, float | None]] = mapped_column(JSONB)
    source: Mapped[str] = mapped_column(String(200))
    is_demo: Mapped[bool] = mapped_column(default=False)


class Chat(SchoolOwned):
    """One conversation of one user with the assistant. Only that user can open or delete it."""

    __tablename__ = "chats"
    __table_args__ = (
        UniqueConstraint("school_id", "id"),
        same_school("user_id", "users"),
    )

    user_id: Mapped[int] = mapped_column(index=True)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class ChatMessage(SchoolOwned):
    __tablename__ = "chat_messages"
    __table_args__ = (same_school("chat_id", "chats"),)

    chat_id: Mapped[int] = mapped_column(index=True)
    question: Mapped[str] = mapped_column(String(500))
    understood: Mapped[dict] = mapped_column(JSONB)  # what was looked up, for "and last month?"
    outcome: Mapped[str] = mapped_column(String(20))
    answer: Mapped[str] = mapped_column(Text)
    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
