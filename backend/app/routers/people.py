"""IDs of the school. Only the admin creates and changes them, and nobody is ever deleted:
records would go with them. An ID that is not needed is switched off."""

import csv
import io
import re

from fastapi import APIRouter, status
from pydantic import ValidationError
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import scope
from app.changes import class_name, conflict, lock_school, note, unfit, words_for
from app.models import Level, ParentLink, Role, School, SchoolClass, Student, User
from app.schemas import UserOut
from app.schemas_school import (
    ActiveIn,
    ChildrenIn,
    IdSlip,
    IdUse,
    ImportIn,
    ImportOut,
    ImportRow,
    PersonIn,
    StudentChange,
    StudentRow,
    UserChange,
)
from app.security import (
    AdminUser,
    Db,
    Identity,
    LeaderUser,
    end_sessions,
    hasher,
    starting_password,
)

router = APIRouter(tags=["people"])
MAX_ROWS = 200
FIXED = "This is a one-click demo account. Its login cannot be changed"
LEVELS = {Level.principal: "principal", Level.vice_principal: "vice principal"}


def _user(db: Session, user: Identity, user_id: int) -> User:
    return scope.get_or_404(
        db, select(User).where(User.school_id == user.school_id, User.id == user_id)
    )


def _student(db: Session, user: Identity, student_id: int) -> Student:
    return scope.get_or_404(
        db, select(Student).where(Student.school_id == user.school_id, Student.id == student_id)
    )


def _class(db: Session, user: Identity, class_id: int) -> SchoolClass:
    return scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))


def _free_roll(db: Session, class_id: int) -> int:
    last = db.scalar(select(func.max(Student.roll_no)).where(Student.class_id == class_id))
    return (last or 0) + 1


def _link(db: Session, user: Identity, parent_id: int, student_ids: list[int]) -> None:
    for student_id in dict.fromkeys(student_ids):
        _student(db, user, student_id)
        db.add(ParentLink(school_id=user.school_id, parent_id=parent_id, student_id=student_id))


def _add(db: Session, user: Identity, school: School, body: PersonIn, password: str) -> IdSlip:
    """One new ID. The caller holds the lock of the school. password is hashed here; an empty one
    is for a preview, which is never saved."""
    login_name = f"{school.code}-{school.next_login_no:04d}"
    school.next_login_no += 1
    if body.kind == "student":
        _class(db, user, body.class_id)
        row = Student(
            school_id=user.school_id,
            class_id=body.class_id,
            roll_no=body.roll_no or _free_roll(db, body.class_id),
            admission_no=body.admission_no or login_name.upper(),
            full_name=body.full_name,
            login_name=login_name,
            is_active=True,
        )
    else:
        row = User(
            school_id=user.school_id,
            email=body.email,
            login_name=login_name,
            password_hash=hasher.hash(password) if password else "",
            full_name=body.full_name,
            role=Role(body.kind),
            level=body.level,
            is_active=True,
            must_change_password=True,
        )
    db.add(row)
    db.flush()
    if body.kind == "parent":
        _link(db, user, row.id, body.child_ids)
        db.flush()
    return IdSlip(
        id=row.id,
        kind=body.kind,
        full_name=body.full_name,
        login_name=login_name,
        starting_password=None if body.kind == "student" else password,
    )


@router.get("/id-limits")
def id_limits(user: AdminUser, db: Db) -> IdUse:
    school = scope.get_or_404(db, select(School).where(School.id == user.school_id))

    def count(model, *rules) -> int:
        query = select(func.count()).select_from(model)
        return db.scalar(query.where(model.school_id == user.school_id, model.is_active, *rules))

    return IdUse(
        staff_used=count(User, User.role != Role.parent),
        staff_limit=school.staff_limit,
        student_used=count(Student),
        student_limit=school.student_limit,
    )


@router.get("/people/students", response_model=list[StudentRow])
def all_students(user: LeaderUser, db: Db):
    """Also students whose ID is switched off."""
    return db.scalars(
        select(Student)
        .where(Student.school_id == user.school_id)
        .order_by(Student.class_id, Student.roll_no)
    ).all()


@router.post("/people", status_code=status.HTTP_201_CREATED)
def add_person(body: PersonIn, user: AdminUser, db: Db) -> IdSlip:
    password = starting_password()
    slip = _add(db, user, lock_school(db, user), body, password)
    note(db, user, "people", f"Added the {body.kind} {slip.full_name} ({slip.login_name})")
    db.commit()
    return slip


# One line of a file: its columns, and which of them must be filled.
COLUMNS = {
    "student": ("name", "class", "roll number", "admission number"),
    "teacher": ("name", "email", "level"),
    "parent": ("name", "email", "children"),
}
NEEDED = {"student": {"name", "class"}, "teacher": {"name"}, "parent": {"name"}}


def _read(text: str, kind: str) -> tuple[list[tuple[int, dict[str, str]]], str | None]:
    """Lines with their number in the file, or what is wrong with the whole file."""
    text = text.removeprefix("\ufeff").replace("\x00", "")
    if "\ufffd" in text:
        return [], "Some letters cannot be read. Save the file as “CSV UTF-8” and try again"
    first = text.split("\n", 1)[0]
    separator = ";" if first.count(";") > first.count(",") else ","
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=separator)
    wanted, lines = COLUMNS[kind], []
    try:
        head = [" ".join(cell.lower().split()) for cell in next(reader, [])]
        if missing := [name for name in wanted if name in NEEDED[kind] and name not in head]:
            return [], f"The first line must name the columns. Missing: {', '.join(missing)}"
        if unknown := [name for name in head if name not in wanted]:
            return [], f"Unknown column: {unknown[0][:40] or 'one without a name'}"
        if len(set(head)) != len(head):
            return [], "A column is there twice"
        for cells in reader:
            if not any(cell.strip() for cell in cells):
                continue
            row = dict.fromkeys(wanted, "") | dict(zip(head, map(str.strip, cells), strict=False))
            if len(cells) > len(head):
                row["too many"] = "yes"
            lines.append((reader.line_num, row))
            if len(lines) > MAX_ROWS:
                return [], f"A file can have {MAX_ROWS} people. Split it into smaller files"
    except csv.Error:
        return [], "This is not a CSV file"
    return lines, None if lines else "The file has no people in it"


def _person(db: Session, user: Identity, kind: str, row: dict, classes: dict) -> PersonIn:
    """Raises ValueError with a reason that fits beside the line."""
    if "too many" in row:
        raise ValueError("This line has more cells than the first line")
    values: dict = {"kind": kind, "full_name": row["name"]}
    if kind == "student":
        found = re.fullmatch(r"(\d{1,2})\W*([A-Z0-9]{1,5})", row["class"].upper())
        place = f"{found[1]}-{found[2]}" if found else ""
        if place not in classes:
            there = f"There is no class {row['class'][:20]}"
            raise ValueError(there if row["class"] else "Class is empty")
        values |= {"class_id": classes[place], "admission_no": row["admission number"]}
        if roll := row["roll number"]:
            if not (roll.isascii() and roll.isdigit() and 1 <= int(roll) <= 999):
                raise ValueError("The roll number must be from 1 to 999")
            values["roll_no"] = int(roll)
    else:
        values["email"] = row["email"]
    if kind == "teacher" and (level := row["level"].lower()) not in ("", "teacher"):
        levels = {name: key for key, name in LEVELS.items()}
        if level not in levels:
            raise ValueError("Level can be teacher, vice principal or principal")
        values["level"] = levels[level]
    if kind == "parent":
        values["child_ids"] = []
        for number in filter(None, (one.strip() for one in row["children"].split(";"))):
            child = db.scalar(
                select(Student.id).where(
                    Student.school_id == user.school_id, Student.admission_no == number
                )
            )
            if child is None:
                raise ValueError(f"No student has the admission number {number[:20]}")
            values["child_ids"].append(child)
    return PersonIn(**values)


def _reason(error: Exception) -> str:
    if isinstance(error, ValidationError):
        return error.errors()[0]["msg"].removeprefix("Value error, ")
    if isinstance(error, IntegrityError):
        if words := words_for(error):
            return words
        raise error
    return str(error)


@router.post("/people/import")
def import_people(body: ImportIn, user: AdminUser, db: Db) -> ImportOut:
    """Without save this is a preview: the same steps, and then everything is undone. With save,
    one wrong line means that nobody is added."""
    columns = [name.capitalize() for name in COLUMNS[body.kind]]
    lines, problem = _read(body.text, body.kind)
    if problem:
        return ImportOut(columns=columns, rows=[], problem=problem)
    school = lock_school(db, user)
    classes = {class_name(row): row.id for row in db.scalars(scope.classes(user))}
    rows, slips = [], []
    for number, row in lines:
        error = None
        try:
            person = _person(db, user, body.kind, row, classes)
            with db.begin_nested():
                slips.append(
                    _add(db, user, school, person, starting_password() if body.save else "")
                )
        except (ValueError, IntegrityError) as wrong:
            error = _reason(wrong)
        cells = [row[name][:120] for name in COLUMNS[body.kind]]
        rows.append(ImportRow(line=number, cells=cells, error=error))
    if not body.save or any(row.error for row in rows):
        db.rollback()
        return ImportOut(columns=columns, rows=rows)
    note(db, user, "people", f"Added {len(slips)} {body.kind}s from a file")
    db.commit()
    return ImportOut(columns=columns, rows=rows, saved=True, slips=slips)


@router.patch("/users/{user_id}", response_model=UserOut)
def change_user(user_id: int, body: UserChange, user: AdminUser, db: Db):
    lock_school(db, user)
    row = _user(db, user, user_id)
    if row.is_fixed and (body.email, body.level) != (row.email, row.level):
        raise conflict(FIXED)
    if body.level and row.role is not Role.teacher:
        raise unfit("Only a teacher can have a level")
    if body.full_name != row.full_name:
        note(db, user, "people", f"Changed the name of {row.full_name} to {body.full_name}")
    if body.email != row.email:
        note(db, user, "people", f"Changed the email of {body.full_name}")
    if body.level != row.level:
        level = LEVELS[body.level] if body.level else "teacher"
        note(db, user, "people", f"Changed the level of {body.full_name} to {level}")
    row.full_name, row.email, row.level = body.full_name, body.email, body.level
    db.commit()
    return row


@router.post("/users/{user_id}/password")
def reset_password(user_id: int, user: AdminUser, db: Db) -> IdSlip:
    """A new starting password. The old one and all open sessions stop working."""
    row = _user(db, user, user_id)
    if row.is_fixed:
        raise conflict(FIXED)
    if row.id == user.user_id:
        raise conflict("Change your own password on the page “Change password”")
    password = starting_password()
    row.password_hash, row.must_change_password = hasher.hash(password), True
    end_sessions(db, row.id)
    note(db, user, "people", f"Gave {row.full_name} a new starting password")
    db.commit()
    return IdSlip(
        id=row.id,
        kind=row.role.value,
        full_name=row.full_name,
        login_name=row.login_name,
        starting_password=password,
    )


@router.put("/users/{user_id}/active", response_model=UserOut)
def switch_user(user_id: int, body: ActiveIn, user: AdminUser, db: Db):
    lock_school(db, user)
    row = _user(db, user, user_id)
    if row.is_active == body.is_active:
        return row
    if not body.is_active:
        if row.is_fixed:
            raise conflict(FIXED)
        if row.id == user.user_id:
            raise conflict("You cannot switch off your own login")
        others = select(func.count()).where(
            User.school_id == user.school_id,
            User.role == Role.admin,
            User.is_active,
            User.id != row.id,
        )
        # Two admins could switch off each other at the same moment. The lock makes one wait.
        if row.role is Role.admin and not db.scalar(others):
            raise conflict("This is the last admin of the school")
        end_sessions(db, row.id)
    row.is_active = body.is_active
    verb = "Switched on" if body.is_active else "Switched off"
    note(db, user, "people", f"{verb} the login of {row.full_name}")
    db.commit()
    return row


@router.put("/users/{user_id}/children", status_code=status.HTTP_204_NO_CONTENT)
def set_children(user_id: int, body: ChildrenIn, user: AdminUser, db: Db) -> None:
    lock_school(db, user)
    row = _user(db, user, user_id)
    if row.role is not Role.parent:
        raise unfit("Only a parent can have children here")
    if row.is_fixed:
        raise conflict(FIXED)
    db.execute(
        delete(ParentLink).where(
            ParentLink.school_id == user.school_id, ParentLink.parent_id == row.id
        )
    )
    _link(db, user, row.id, body.student_ids)
    db.flush()
    names = db.scalars(
        select(Student.full_name)
        .where(Student.school_id == user.school_id, Student.id.in_(body.student_ids))
        .order_by(Student.id)
    ).all()
    note(db, user, "people", f"Children of {row.full_name}: {', '.join(names) or 'none'}")
    db.commit()


@router.patch("/students/{student_id}", response_model=StudentRow)
def change_student(student_id: int, body: StudentChange, user: AdminUser, db: Db):
    """Marks and attendance belong to the student, so they stay when the class changes."""
    lock_school(db, user)
    row = _student(db, user, student_id)
    new = _class(db, user, body.class_id)
    moved = row.class_id != new.id
    roll = body.roll_no or (_free_roll(db, new.id) if moved else row.roll_no)
    number = body.admission_no or row.admission_no
    if row.full_name != body.full_name:
        note(db, user, "people", f"Changed the name of {row.full_name} to {body.full_name}")
    if moved:
        note(db, user, "people", f"Moved {body.full_name} to {class_name(new)}")
    elif (row.roll_no, row.admission_no) != (roll, number):
        note(db, user, "people", f"Changed the numbers of {body.full_name}")
    row.full_name, row.class_id, row.roll_no = body.full_name, new.id, roll
    row.admission_no = number
    db.commit()
    return row


@router.put("/students/{student_id}/active", response_model=StudentRow)
def switch_student(student_id: int, body: ActiveIn, user: AdminUser, db: Db):
    lock_school(db, user)
    row = _student(db, user, student_id)
    if not body.is_active and db.scalar(
        select(ParentLink.id)
        .join(User, User.id == ParentLink.parent_id)
        .where(ParentLink.student_id == row.id, User.is_fixed)
    ):
        raise conflict("This child belongs to the one-click demo parent")
    if row.is_active != body.is_active:
        row.is_active = body.is_active
        verb = "Brought back" if body.is_active else "Switched off"
        note(db, user, "people", f"{verb} the student {row.full_name}")
        db.commit()
    return row
