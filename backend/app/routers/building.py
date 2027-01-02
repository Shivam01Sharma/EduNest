"""The admin builds the school: year, bell times, logo, departments, subjects, classes."""

import datetime as dt
import io
from typing import Annotated, Literal

from fastapi import APIRouter, File, Query, Response, UploadFile, status
from PIL import Image, ImageOps
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app import scope
from app.changes import class_name, conflict, lock_school, note, teacher, unfit
from app.models import (
    Change,
    Department,
    Role,
    School,
    SchoolClass,
    SchoolLogo,
    SchoolPeriod,
    Student,
    Subject,
    TeacherAssignment,
    TimetableSlot,
    User,
)
from app.routers.timetable import refuse_clash
from app.schemas import ClassOut, SubjectOut
from app.schemas_school import (
    ChangeOut,
    ClassIn,
    ClassSubject,
    ClassTeachers,
    DepartmentIn,
    DepartmentOut,
    Period,
    SettingsIn,
    SettingsOut,
    SetupOut,
    SubjectIn,
    TeacherIn,
)
from app.security import AdminUser, CurrentUser, Db, Identity, StaffUser

router = APIRouter(tags=["building the school"])
MAX_LOGO = 1024 * 1024
LOGO_SIDE = 256


def _periods(db: Session, user: Identity) -> list[SchoolPeriod]:
    query = select(SchoolPeriod).where(SchoolPeriod.school_id == user.school_id)
    return list(db.scalars(query.order_by(SchoolPeriod.period)))


@router.get("/setup")
def setup(user: AdminUser, db: Db) -> SetupOut:
    """What really exists, for the guide of a new school."""

    def count(model, *rules) -> int:
        query = select(func.count()).select_from(model)
        return db.scalar(query.where(model.school_id == user.school_id, *rules))

    return SetupOut(
        classes=count(SchoolClass),
        subjects=count(Subject),
        teachers=count(User, User.role == Role.teacher, User.is_active),
        students=count(Student, Student.is_active),
        lessons=count(TimetableSlot),
    )


# Settings


@router.get("/school/settings")
def get_settings(user: StaffUser, db: Db) -> SettingsOut:
    school = scope.get_or_404(db, select(School).where(School.id == user.school_id))
    return SettingsOut(
        academic_year=school.academic_year,
        week_days=school.week_days,
        logo_version=school.logo_version,
        periods=[Period.model_validate(one, from_attributes=True) for one in _periods(db, user)],
    )


@router.put("/school/settings")
def save_settings(body: SettingsIn, user: AdminUser, db: Db) -> SettingsOut:
    """Lessons follow the new times of their period. A period with lessons cannot be taken away."""
    school = lock_school(db, user)
    lessons = TimetableSlot.school_id == user.school_id
    lost = db.execute(
        select(TimetableSlot.period, func.count())
        .where(lessons, TimetableSlot.period > len(body.periods))
        .group_by(TimetableSlot.period)
        .order_by(TimetableSlot.period)
    ).first()
    if lost:
        raise conflict(
            f"Period {lost[0]} has {lost[1]} lessons. Remove them from the timetable first"
        )
    if body.week_days == 5 and db.scalar(
        select(TimetableSlot.id).where(lessons, TimetableSlot.weekday > 5).limit(1)
    ):
        raise conflict("There are lessons on Saturday. Remove them from the timetable first")
    if school.academic_year != body.academic_year:
        # All classes of a school are in its current year.
        db.execute(
            update(SchoolClass)
            .where(SchoolClass.school_id == user.school_id)
            .values(academic_year=body.academic_year)
        )
        note(db, user, "settings", f"Changed the school year to {body.academic_year}")
        school.academic_year = body.academic_year
    if school.week_days != body.week_days:
        note(db, user, "settings", f"Changed the school week to {body.week_days} days")
        school.week_days = body.week_days
    before = [(one.period, one.starts_at, one.ends_at) for one in _periods(db, user)]
    after = [(one.period, one.starts_at, one.ends_at) for one in body.periods]
    if before != after:
        db.execute(delete(SchoolPeriod).where(SchoolPeriod.school_id == user.school_id))
        for period, starts_at, ends_at in after:
            times = {"starts_at": starts_at, "ends_at": ends_at}
            db.add(SchoolPeriod(school_id=user.school_id, period=period, **times))
            db.execute(
                update(TimetableSlot).where(lessons, TimetableSlot.period == period).values(**times)
            )
        note(db, user, "settings", f"Changed the bell times, {len(after)} periods")
    db.commit()
    return get_settings(user, db)


def _clean_png(content: bytes) -> bytes:
    """Draw the picture again in a small size. What was hidden in the file does not survive."""
    if len(content) > MAX_LOGO:
        raise unfit("The picture is larger than 1 MB")
    try:
        picture = Image.open(io.BytesIO(content), formats=["PNG", "JPEG", "WEBP"])
        if max(picture.size) > 4000 or min(picture.size) < 32:
            raise unfit("The picture must be between 32 and 4000 pixels wide and high")
        picture = ImageOps.exif_transpose(picture).convert("RGBA")
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise unfit("This is not a PNG, JPEG or WebP picture") from error
    picture.thumbnail((LOGO_SIDE, LOGO_SIDE))
    clean = Image.new("RGBA", picture.size)
    clean.paste(picture)
    out = io.BytesIO()
    clean.save(out, "PNG")
    return out.getvalue()


@router.get("/school/logo", response_class=Response)
def get_logo(user: CurrentUser, db: Db) -> Response:
    logo = scope.get_or_404(db, select(SchoolLogo).where(SchoolLogo.school_id == user.school_id))
    return Response(logo.png, media_type="image/png", headers={"X-Content-Type-Options": "nosniff"})


@router.post("/school/logo", status_code=status.HTTP_204_NO_CONTENT)
def save_logo(
    user: AdminUser,
    db: Db,
    file: Annotated[UploadFile, File(description="PNG, JPEG or WebP, 1 MB")],
) -> None:
    png = _clean_png(file.file.read(MAX_LOGO + 1))
    school = lock_school(db, user)
    db.execute(delete(SchoolLogo).where(SchoolLogo.school_id == user.school_id))
    db.add(SchoolLogo(school_id=user.school_id, png=png))
    school.logo_version += 1
    note(db, user, "settings", "Changed the school logo")
    db.commit()


@router.delete("/school/logo", status_code=status.HTTP_204_NO_CONTENT)
def delete_logo(user: AdminUser, db: Db) -> None:
    school = lock_school(db, user)
    db.execute(delete(SchoolLogo).where(SchoolLogo.school_id == user.school_id))
    school.logo_version = 0
    note(db, user, "settings", "Removed the school logo")
    db.commit()


# Departments and subjects


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(user: StaffUser, db: Db):
    return db.scalars(
        select(Department).where(Department.school_id == user.school_id).order_by(Department.name)
    ).all()


def _head(db: Session, user: Identity, head_id: int | None) -> str:
    return teacher(db, user, head_id).full_name if head_id else "nobody"


@router.post("/departments", status_code=status.HTTP_201_CREATED, response_model=DepartmentOut)
def add_department(body: DepartmentIn, user: AdminUser, db: Db):
    lock_school(db, user)
    head = _head(db, user, body.head_id)
    row = Department(school_id=user.school_id, **body.model_dump())
    db.add(row)
    note(db, user, "classes", f"Added the department {body.name}, head: {head}")
    db.commit()
    return row


@router.patch("/departments/{department_id}", response_model=DepartmentOut)
def change_department(department_id: int, body: DepartmentIn, user: AdminUser, db: Db):
    lock_school(db, user)
    row = scope.get_or_404(
        db,
        select(Department).where(
            Department.school_id == user.school_id, Department.id == department_id
        ),
    )
    if body.head_id != row.head_id:
        head = _head(db, user, body.head_id)
        note(db, user, "classes", f"Head of {body.name}: {head}")
    if body.name != row.name:
        note(db, user, "classes", f"Renamed the department {row.name} to {body.name}")
    row.name, row.head_id = body.name, body.head_id
    db.commit()
    return row


def _department(db: Session, user: Identity, department_id: int | None) -> None:
    if department_id is not None:
        scope.get_or_404(
            db,
            select(Department).where(
                Department.school_id == user.school_id, Department.id == department_id
            ),
        )


def _subject(db: Session, user: Identity, subject_id: int) -> Subject:
    return scope.get_or_404(
        db, select(Subject).where(Subject.school_id == user.school_id, Subject.id == subject_id)
    )


@router.post("/subjects", status_code=status.HTTP_201_CREATED, response_model=SubjectOut)
def add_subject(body: SubjectIn, user: AdminUser, db: Db):
    _department(db, user, body.department_id)
    row = Subject(school_id=user.school_id, **body.model_dump())
    db.add(row)
    note(db, user, "classes", f"Added the subject {body.name}")
    db.commit()
    return row


@router.patch("/subjects/{subject_id}", response_model=SubjectOut)
def change_subject(subject_id: int, body: SubjectIn, user: AdminUser, db: Db):
    row = _subject(db, user, subject_id)
    _department(db, user, body.department_id)
    row.code, row.name, row.department_id = body.code, body.name, body.department_id
    note(db, user, "classes", f"Changed the subject {body.name}")
    db.commit()
    return row


# Classes


@router.post("/classes", status_code=status.HTTP_201_CREATED, response_model=ClassOut)
def add_class(body: ClassIn, user: AdminUser, db: Db):
    school = lock_school(db, user)
    if body.class_teacher_id:
        teacher(db, user, body.class_teacher_id)
    row = SchoolClass(
        school_id=user.school_id, academic_year=school.academic_year, **body.model_dump()
    )
    db.add(row)
    note(db, user, "classes", f"Added the class {body.grade}-{body.section}")
    db.commit()
    return row


@router.patch("/classes/{class_id}", response_model=ClassOut)
def change_class(class_id: int, body: ClassIn, user: AdminUser, db: Db):
    lock_school(db, user)
    row = scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))
    old = class_name(row)
    new = f"{body.grade}-{body.section}"
    if body.class_teacher_id != row.class_teacher_id:
        chosen = body.class_teacher_id
        name = teacher(db, user, chosen).full_name if chosen else "nobody"
        note(db, user, "classes", f"Class teacher of {new}: {name}")
    if new != old:
        note(db, user, "classes", f"Renamed the class {old} to {new}")
    row.grade, row.section, row.class_teacher_id = body.grade, body.section, body.class_teacher_id
    db.commit()
    return row


@router.get("/classes/{class_id}/teachers")
def class_teachers(class_id: int, user: StaffUser, db: Db) -> ClassTeachers:
    row = scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))
    subjects = db.execute(
        select(
            Subject.id.label("subject_id"),
            Subject.name.label("subject_name"),
            User.id.label("teacher_id"),
            User.full_name.label("teacher_name"),
        )
        .join(TeacherAssignment, TeacherAssignment.subject_id == Subject.id)
        .join(User, User.id == TeacherAssignment.teacher_id)
        .where(TeacherAssignment.school_id == user.school_id, TeacherAssignment.class_id == row.id)
        .order_by(Subject.id, User.id)
    )
    own = row.class_teacher_id
    return ClassTeachers(
        class_teacher=db.scalar(
            select(User.full_name).where(User.school_id == user.school_id, User.id == own)
        )
        if own
        else None,
        subjects=[ClassSubject.model_validate(one) for one in subjects],
    )


@router.put("/classes/{class_id}/subjects/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def set_teacher(class_id: int, subject_id: int, body: TeacherIn, user: AdminUser, db: Db) -> None:
    """Who teaches this subject in this class. The lessons go to the new teacher in the same step,
    or nothing is changed. Access follows at once, and marks stay with the student."""
    lock_school(db, user)
    place = scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))
    subject = _subject(db, user, subject_id)
    lessons = db.scalars(
        select(TimetableSlot).where(
            TimetableSlot.school_id == user.school_id,
            TimetableSlot.class_id == place.id,
            TimetableSlot.subject_id == subject.id,
        )
    ).all()
    name = "nobody"
    if body.teacher_id is None:
        if lessons:
            raise conflict(
                f"{subject.name} has {len(lessons)} lessons in {class_name(place)}. "
                "Remove them from the timetable first"
            )
    else:
        name = (chosen := teacher(db, user, body.teacher_id)).full_name
        for lesson in lessons:
            refuse_clash(db, user, chosen, lesson.weekday, lesson.period, besides=lesson.id)
            lesson.teacher_id = chosen.id
    db.execute(
        delete(TeacherAssignment).where(
            TeacherAssignment.school_id == user.school_id,
            TeacherAssignment.class_id == place.id,
            TeacherAssignment.subject_id == subject.id,
        )
    )
    if body.teacher_id is not None:
        db.add(
            TeacherAssignment(
                school_id=user.school_id,
                teacher_id=body.teacher_id,
                class_id=place.id,
                subject_id=subject.id,
            )
        )
    note(db, user, "classes", f"{subject.name} in {class_name(place)}: {name}")
    db.commit()


# History


@router.get("/history")
def history(
    user: AdminUser,
    db: Db,
    kind: Annotated[Literal["people", "classes", "timetable", "settings"] | None, Query()] = None,
    by: Annotated[int | None, Query(description="A user")] = None,
    day: Annotated[dt.date | None, Query()] = None,
    before: Annotated[int | None, Query(description="Older than this line")] = None,
) -> list[ChangeOut]:
    """The newest 60 lines."""
    query = (
        select(
            Change.id,
            Change.at,
            Change.user_id,
            User.full_name.label("who"),
            User.role,
            Change.kind,
            Change.what,
        )
        .join(User, User.id == Change.user_id)
        .where(Change.school_id == user.school_id)
        .order_by(Change.id.desc())
        .limit(60)
    )
    if kind:
        query = query.where(Change.kind == kind)
    if by:
        query = query.where(Change.user_id == by)
    if day:
        query = query.where(func.date(func.timezone("Asia/Kolkata", Change.at)) == day)
    if before:
        query = query.where(Change.id < before)
    return [ChangeOut.model_validate(row) for row in db.execute(query)]
