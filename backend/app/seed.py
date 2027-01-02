"""Fill the database with fictional demo data. The same seed always gives the same data.

    python -m app.seed           fill an empty database
    python -m app.seed --reset   delete everything in the database, then fill it

All schools, people and notices are invented. Attendance and marks are random draws from
simple rules, not real records, and must not be used to train or evaluate the risk model.
"""

import argparse
import datetime as dt
import json
import random
import re
from pathlib import Path

from langchain_core.embeddings import Embeddings
from sqlalchemy import Engine, cast, create_engine, func, insert, literal, select, text, update
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import set_school
from app.models import (
    Attendance,
    Audience,
    ExamResult,
    Notice,
    NoticeChunk,
    ParentLink,
    RiskRecord,
    Role,
    School,
    SchoolClass,
    Student,
    Subject,
    TeacherAssignment,
    TimetableSlot,
    User,
)
from app.rag.embedding import get_embedder
from app.rag.index import chunk_rows
from app.security import hasher
from app.seed_base import add_base, enter

SEED = 2026
ACADEMIC_YEAR = "2026-27"
RISK_RECORDS = Path(__file__).with_name("demo_risk_records.json")  # made by ml/risk/demo_records.py
NOTICES = Path(__file__).with_name("demo_notices.txt")
CLASSES = [(9, "A"), (9, "B"), (10, "A"), (10, "B")]
SUBJECTS = [
    ("ENG", "English", 4),
    ("HIN", "Hindi", 5),
    ("MAT", "Mathematics", -6),
    ("SCI", "Science", -3),
    ("SST", "Social Science", 1),
    ("CSC", "Computer Science", 6),
]
EXAMS = [
    ("Unit Test 1", dt.date(2026, 8, 10), 40),
    ("Mid-Term", dt.date(2026, 9, 21), 80),
    ("Unit Test 2", dt.date(2026, 11, 23), 40),
]
TERM = (dt.date(2026, 7, 1), dt.date(2026, 12, 18))
HOLIDAYS = {dt.date(2026, 10, 2), dt.date(2026, 12, 4)} | {
    dt.date(2026, 11, day) for day in range(5, 14)
}
PERIODS = [
    (dt.time(8, 0), dt.time(8, 45)),
    (dt.time(8, 45), dt.time(9, 30)),
    (dt.time(9, 30), dt.time(10, 15)),
    (dt.time(10, 45), dt.time(11, 30)),
    (dt.time(11, 30), dt.time(12, 15)),
    (dt.time(12, 15), dt.time(13, 0)),
]
SCHOOLS = [
    {
        "slug": "neem-valley",
        "name": "Neem Valley Demo School",
        "city": "Rampura (fictional)",
        "sizes": (31, 29, 30, 30),
    },
    {
        "slug": "lotus-lake",
        "name": "Lotus Lake Demo Academy",
        "city": "Sundarpur (fictional)",
        "sizes": (30, 28, 32, 28),
    },
    {
        "slug": "banyan-hill",
        "name": "Banyan Hill Demo Public School",
        "city": "Devgarh (fictional)",
        "sizes": (32, 30, 31, 29),
    },
]
FIRST = [
    "Aarav",
    "Aditi",
    "Advik",
    "Ananya",
    "Arjun",
    "Avni",
    "Dev",
    "Diya",
    "Farhan",
    "Gauri",
    "Harsh",
    "Ishaan",
    "Isha",
    "Jasleen",
    "Kabir",
    "Kavya",
    "Krish",
    "Lakshmi",
    "Meera",
    "Mohit",
    "Naina",
    "Neel",
    "Nikita",
    "Omar",
    "Pari",
    "Pranav",
    "Rhea",
    "Rohan",
    "Saanvi",
    "Sameer",
    "Sara",
    "Shaurya",
    "Simran",
    "Tanvi",
    "Tara",
    "Uday",
    "Vani",
    "Vihaan",
    "Yash",
    "Zoya",
]
LAST = [
    "Agarwal",
    "Ansari",
    "Bose",
    "Chauhan",
    "Das",
    "Desai",
    "Fernandes",
    "Gill",
    "Gupta",
    "Iyer",
    "Jain",
    "Joshi",
    "Kapoor",
    "Khan",
    "Kulkarni",
    "Kumar",
    "Mehta",
    "Menon",
    "Mishra",
    "Nair",
    "Patel",
    "Pillai",
    "Rao",
    "Reddy",
    "Saxena",
    "Sethi",
    "Singh",
    "Thakur",
    "Verma",
    "Yadav",
]


def school_days() -> list[dt.date]:
    start, end = TERM
    days = (start + dt.timedelta(n) for n in range((end - start).days + 1))
    return [day for day in days if day.weekday() < 5 and day not in HOLIDAYS]


def attendance_for(rng: random.Random, diligence: float, days: list[dt.date]) -> list[str]:
    """Mostly present. Low diligence means more absence; illness comes in runs of days."""
    miss = min(0.35, max(0.01, 0.06 - 0.045 * diligence))
    statuses, ill_days = [], 0
    for day in days:
        if ill_days == 0 and rng.random() < 0.006:
            ill_days = rng.randint(2, 5)
        if ill_days:
            ill_days -= 1
            statuses.append("absent")
        elif rng.random() < miss * (1.4 if day.weekday() == 0 else 1):
            statuses.append("absent")
        else:
            statuses.append("late" if rng.random() < 0.03 else "present")
    return statuses


def notices_for(school: dict, class_ids: dict[str, int]) -> tuple[list[dict], dict[str, str]]:
    """Notices of one school, and which title replaces which. The file explains its format."""
    place = SCHOOLS.index(school)
    rows, replaces = [], {}
    for block in re.split(r"^## ", NOTICES.read_text(encoding="utf-8"), flags=re.M)[1:]:
        heading, body = block.split("\n", 1)
        title, audience, published, *rest = heading.split(" | ")
        options = dict(option.split("=", 1) for option in rest)
        if options.get("only", school["slug"]) != school["slug"]:
            continue
        if "replaces" in options:
            replaces[title] = options["replaces"]
        rows.append(
            {
                "title": title,
                "body": re.sub(
                    r"\[\[(.+?)\]\]", lambda fact: fact[1].split("|")[place], body
                ).strip(),
                "audience": Audience(audience),
                "class_id": class_ids[options["class"]] if "class" in options else None,
                "published_on": dt.date.fromisoformat(published),
                "is_demo": True,
            }
        )
    return rows, replaces


def risk_records_for(index: int, student_ids: list[int], traits: list[tuple]) -> list[dict]:
    """Give the more diligent and able students the records of more engaged learners."""
    data = json.loads(RISK_RECORDS.read_text(encoding="utf-8"))
    pool = data["schools"][index]
    order = sorted(range(len(student_ids)), key=lambda i: -sum(traits[i]))
    step = (len(pool) - 1) / (len(order) - 1)
    return [
        {
            "student_id": student_ids[i],
            "as_of_day": data["cutoff_day"],
            "features": pool[round(place * step)],
            "source": data["label"],
            "is_demo": True,
        }
        for place, i in enumerate(order)
    ]


def bulk_add(db: Session, model, school_id: int, rows: list[dict]) -> None:
    """Insert many rows in one statement, one array per column (COPY does not allow RLS)."""
    columns = [model.__table__.c[name] for name in rows[0]]
    arrays = [cast([row[c.name] for row in rows], ARRAY(c.type)) for c in columns]
    data = func.unnest(*arrays).table_valued(*[c.name for c in columns]).render_derived()
    names = ["school_id", *(c.name for c in columns)]
    db.execute(insert(model).from_select(names, select(literal(school_id), *data.c)))


def seed_school(
    db: Session, index: int, school: dict, rng: random.Random, password: str, embedder: Embeddings
) -> None:
    code = school["slug"].split("-")[0]
    school_id = db.scalar(text("SELECT nextval(pg_get_serial_sequence('schools', 'id'))"))
    set_school(db, school_id)
    db.add(
        School(
            id=school_id,
            slug=school["slug"],
            name=school["name"],
            city=school["city"],
            is_demo=True,
            code=code,
        )
    )
    db.flush()

    def add(model, rows: list[dict]) -> list[int]:
        query = insert(model).returning(model.id, sort_by_parameter_order=True)
        return list(db.scalars(query, [{"school_id": school_id, **row} for row in rows]))

    def person() -> str:
        return f"{rng.choice(FIRST)} {rng.choice(LAST)}"

    class_ids = add(
        SchoolClass,
        [{"grade": g, "section": s, "academic_year": ACADEMIC_YEAR} for g, s in CLASSES],
    )
    subject_ids = add(Subject, [{"code": code, "name": name} for code, name, _ in SUBJECTS])

    # Students. Roughly one in eight shares a parent (and surname) with an older student.
    students, traits, families = [], [], []
    for class_index, size in enumerate(school["sizes"]):
        for roll in range(1, size + 1):
            sibling = class_index >= 2 and rng.random() < 0.25
            only_children = [f for f in families if len(f) == 1 and f[0] < sum(school["sizes"][:2])]
            surname = rng.choice(LAST)
            if sibling and only_children:
                family = rng.choice(only_children)
                surname = students[family[0]]["full_name"].split()[-1]
                family.append(len(students))
            else:
                families.append([len(students)])
            students.append(
                {
                    "class_id": class_ids[class_index],
                    "admission_no": f"D{school_id}{len(students) + 1:04d}",
                    "roll_no": roll,
                    "full_name": f"{rng.choice(FIRST)} {surname}",
                }
            )
            diligence = rng.gauss(0, 1)
            traits.append((diligence, 0.5 * diligence + 0.87 * rng.gauss(0, 1)))
    # Login names count the users first and then the students, as migration 0006 does.
    staff = 1 + 2 * len(SUBJECTS)
    first = staff + len(families) + 1
    student_ids = add(
        Student,
        [row | {"login_name": f"{code}-{n:04d}"} for n, row in enumerate(students, first)],
    )

    # One admin, two teachers per subject (one per grade), one parent per family.
    domain = f"{school['slug']}.example"
    people = [("admin", Role.admin, person())]
    people += [(f"teacher{n}", Role.teacher, person()) for n in range(1, 2 * len(SUBJECTS) + 1)]
    people += [
        (
            f"parent{n}",
            Role.parent,
            f"{rng.choice(FIRST)} {students[family[0]]['full_name'].split()[-1]}",
        )
        for n, family in enumerate(families, 1)
    ]
    # Every demo account has the same known password, so one slow hash per school is enough.
    password_hash = hasher.hash(password)
    user_ids = add(
        User,
        [
            {
                "email": f"{login}@{domain}",
                "password_hash": password_hash,
                "full_name": name,
                "role": role,
                "is_active": True,
                "login_name": f"{code}-{n:04d}",
            }
            for n, (login, role, name) in enumerate(people, 1)
        ],
    )
    teacher_ids = user_ids[1 : 1 + 2 * len(SUBJECTS)]
    parent_ids = user_ids[1 + 2 * len(SUBJECTS) :]
    add(
        ParentLink,
        [
            {"parent_id": parent_id, "student_id": student_ids[index]}
            for parent_id, family in zip(parent_ids, families, strict=True)
            for index in family
        ],
    )

    def teacher_for(class_index: int, subject_index: int) -> int:
        return teacher_ids[2 * subject_index + class_index // 2]

    add(
        TeacherAssignment,
        [
            {"teacher_id": teacher_for(c, s), "class_id": class_id, "subject_id": subject_id}
            for c, class_id in enumerate(class_ids)
            for s, subject_id in enumerate(subject_ids)
        ],
    )
    slots = []
    for c, class_id in enumerate(class_ids):
        for weekday in range(1, 6):
            for period, (starts_at, ends_at) in enumerate(PERIODS, 1):
                s = (period + weekday + c) % len(SUBJECTS)  # shift by class: no teacher clash
                slots.append(
                    {
                        "class_id": class_id,
                        "subject_id": subject_ids[s],
                        "teacher_id": teacher_for(c, s),
                        "weekday": weekday,
                        "period": period,
                        "starts_at": starts_at,
                        "ends_at": ends_at,
                    }
                )
    add(TimetableSlot, slots)

    days = school_days()
    attendance, results = [], []
    for student_id, (diligence, ability) in zip(student_ids, traits, strict=True):
        statuses = attendance_for(rng, diligence, days)
        attendance += [
            {"student_id": student_id, "day": day, "status": status}
            for day, status in zip(days, statuses, strict=True)
        ]
        absent_share = statuses.count("absent") / len(statuses)
        for subject_id, (_, _, ease) in zip(subject_ids, SUBJECTS, strict=True):
            subject_level = 66 + 13 * ability + ease - 60 * absent_share + rng.gauss(0, 5)
            for exam_name, exam_date, max_marks in EXAMS:
                percent = min(99, max(5, subject_level + rng.gauss(0, 5)))
                results.append(
                    {
                        "student_id": student_id,
                        "subject_id": subject_id,
                        "exam_name": exam_name,
                        "exam_date": exam_date,
                        "marks": round(percent * max_marks / 100 * 2) / 2,
                        "max_marks": max_marks,
                    }
                )
    bulk_add(db, Attendance, school_id, attendance)
    bulk_add(db, ExamResult, school_id, results)
    names = [f"{grade}-{section}" for grade, section in CLASSES]
    notices, replaces = notices_for(school, dict(zip(names, class_ids, strict=True)))
    notice_ids = dict(zip((row["title"] for row in notices), add(Notice, notices), strict=True))
    for new, old in replaces.items():
        db.execute(
            update(Notice).where(Notice.id == notice_ids[new]).values(replaces_id=notice_ids[old])
        )
    parts = [(notice_ids[row["title"]], row["title"], row["body"]) for row in notices]
    add(NoticeChunk, chunk_rows(parts, embedder))
    add(RiskRecord, risk_records_for(index, student_ids, traits))


def seed(
    engine: Engine, password: str, *, reset: bool = False, embedder: Embeddings | None = None
) -> dict[str, dict[str, int]]:
    counts = {}
    embedder = embedder or get_embedder()
    with Session(engine) as db, db.begin():
        # Row-level security hides rows from the owner too, so ask the ID counter instead.
        if db.scalar(text("SELECT is_called FROM schools_id_seq")) and not reset:
            raise SystemExit("The database already has data. Use --reset to delete and refill it.")
        db.execute(text("TRUNCATE schools RESTART IDENTITY CASCADE"))
        for index, school in enumerate(SCHOOLS):
            rng = random.Random(SEED + index)  # noqa: S311 - demo data, not security
            seed_school(db, index, school, rng, password, embedder)
        add_base(db)  # after all three, so that every older ID stays the same
        for school in SCHOOLS:
            enter(db, school["slug"])
            counts[school["slug"]] = {
                model.__tablename__: db.scalar(select(func.count()).select_from(model))
                for model in (
                    User,
                    Student,
                    Attendance,
                    ExamResult,
                    TimetableSlot,
                    Notice,
                    RiskRecord,
                )
            }
    return counts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="delete all existing data first")
    args = parser.parse_args()
    settings = get_settings()
    if settings.edunest_env == "production" and args.reset:
        raise SystemExit("Refusing to reset a production database")
    password = settings.demo_password.get_secret_value()
    if not password:
        raise SystemExit("Set DEMO_PASSWORD in .env")
    engine = create_engine(settings.owner_url(), hide_parameters=True)
    for slug, counts in seed(engine, password, reset=args.reset).items():
        print(slug, counts)


if __name__ == "__main__":
    main()
