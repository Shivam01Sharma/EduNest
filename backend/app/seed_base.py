"""Demo data for levels, departments, bell times and ID limits (P7).

    python -m app.seed_base      add it to the present demo database, without a reset

It only adds. No older person, mark, attendance day, lesson, notice or ID changes. Running it a
second time does nothing. The seed calls the same code, so both ways give the same data.
"""

import datetime as dt
import random

from sqlalchemy import create_engine, func, select, text, update
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import lookup, set_school
from app.models import (
    Department,
    Level,
    Role,
    School,
    SchoolClass,
    SchoolPeriod,
    Student,
    Subject,
    TimetableSlot,
    User,
)

SLUGS = ("neem-valley", "lotus-lake", "banyan-hill")
STAFF_LIMIT, STUDENT_LIMIT = 20, 150
DEPARTMENTS = (  # name, subjects, and its head, a new account
    ("Languages", ("ENG", "HIN"), "head1"),
    ("Mathematics and computing", ("MAT", "CSC"), "head2"),
    ("Science and society", ("SCI", "SST"), "head3"),
)
CLASS_TEACHERS = {"9-A": "teacher1", "9-B": "teacher3", "10-A": "teacher2", "10-B": "teacher4"}
# The heads teach no class of their own, so the older teachers see exactly what they saw before.
NEW_STAFF = (
    ("principal", Level.principal),
    ("viceprincipal", Level.vice_principal),
    ("head1", None),
    ("head2", None),
    ("head3", None),
)
FIXED = ("admin", "teacher1", "parent1")  # the one-click logins and the Wall use these
FIRST = ("Asha", "Deepak", "Farah", "Hema", "Imran", "Jaya", "Nandini", "Ravi", "Sunil", "Usha")
LAST = ("Bhatt", "Chopra", "Dutta", "George", "Malik", "Naidu", "Pandey", "Roy", "Shetty", "Varma")


def enter(db: Session, slug: str) -> int:
    """Row-level security hides a school until it is set; its admin's email leads to it."""
    email = f"admin@{slug}.example"
    with lookup(db, "app.login_email", email):
        school_id = db.scalar(select(User.school_id).where(User.email == email))
    if school_id is None:
        raise SystemExit(f"{slug} is not in this database. Run: python -m app.seed")
    set_school(db, school_id)
    return school_id


def _add_to(db: Session, slug: str, rng: random.Random) -> bool:
    school_id = enter(db, slug)
    if db.scalar(select(Department.id).limit(1)):
        return False
    people = {
        user.email.split("@")[0]: user
        for user in db.scalars(select(User).where(User.email.is_not(None)))
    }
    school = db.scalars(select(School)).one()
    school.staff_limit, school.student_limit = STAFF_LIMIT, STUDENT_LIMIT
    people_there = db.scalar(select(func.count(User.id))) + db.scalar(
        select(func.count(Student.id))
    )
    number = max(school.next_login_no, people_there + 1)
    for login, level in NEW_STAFF:
        person = User(
            school_id=school_id,
            email=f"{login}@{slug}.example",
            login_name=f"{school.code}-{number:04d}",
            # The demo password, which every demo account has.
            password_hash=people["admin"].password_hash,
            full_name=f"{rng.choice(FIRST)} {rng.choice(LAST)}",
            role=Role.teacher,
            level=level,
            is_active=True,
        )
        db.add(person)
        db.flush()
        people[login] = person
        number += 1
    school.next_login_no = number
    for login in FIXED:
        people[login].is_fixed = True
    for name, codes, head in DEPARTMENTS:
        row = Department(school_id=school_id, name=name, head_id=people[head].id)
        db.add(row)
        db.flush()
        db.execute(update(Subject).where(Subject.code.in_(codes)).values(department_id=row.id))
    for place in db.scalars(select(SchoolClass)):
        place.class_teacher_id = people[CLASS_TEACHERS[f"{place.grade}-{place.section}"]].id
    times: dict[int, tuple[dt.time, dt.time]] = {
        period: (starts_at, ends_at)
        for period, starts_at, ends_at in db.execute(
            select(TimetableSlot.period, TimetableSlot.starts_at, TimetableSlot.ends_at).distinct()
        )
    }
    for period, (starts_at, ends_at) in sorted(times.items()):
        db.add(
            SchoolPeriod(school_id=school_id, period=period, starts_at=starts_at, ends_at=ends_at)
        )
        db.flush()
    return True


def add_base(db: Session) -> list[str]:
    done = []
    for index, slug in enumerate(SLUGS):
        if _add_to(db, slug, random.Random(7000 + index)):  # noqa: S311 - demo data
            done.append(slug)
        db.flush()
    db.execute(text("SELECT set_config('app.school_id', '', true)"))
    return done


def main() -> None:
    engine = create_engine(get_settings().owner_url(), hide_parameters=True)
    with Session(engine) as db, db.begin():
        print("Added to:", ", ".join(add_base(db)) or "nothing, it is there already")


if __name__ == "__main__":
    main()
