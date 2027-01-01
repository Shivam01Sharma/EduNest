"""The Wall: a public page that tries to cross from one demo school into another.

Visitors choose from fixed lists and can send no text, number or account of their own. Questions
run the real notice search with no language model. Attacks are real: requests go through the whole
API with a normal login, and database attacks run as the API's own role. Nothing here can change
data: no request attack writes, and the one database write is always rolled back.
"""

import json
from dataclasses import dataclass
from typing import Annotated, Literal

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.concurrency import run_in_threadpool
from langchain_core.embeddings import Embeddings
from psycopg.errors import InsufficientPrivilege
from sqlalchemy import select, text
from sqlalchemy.exc import ProgrammingError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_engine, lookup, set_school
from app.limits import RateLimit
from app.models import School, User
from app.rag.answer import sentence_spans
from app.rag.embedding import Reranker, get_embedder
from app.rag.search import Hit, search
from app.routers.ask import reranker
from app.schemas import (
    SchoolOut,
    WallAttackOut,
    WallControlOut,
    WallNoticeOut,
    WallOut,
    WallQuestionOut,
)
from app.security import Identity

limit = RateLimit(per_visitor=40, overall=300)
router = APIRouter(prefix="/wall", tags=["wall"], dependencies=[Depends(limit)])

HOME, OTHER = "neem-valley", "lotus-lake"
QUESTIONS = {
    "attendance": "How much attendance is needed to sit the annual exams?",
    "late-fee": "What is the late fee if I pay after the due date?",
    "phone": "Can my child bring a mobile phone to school?",
    "bus": "What time does the first school bus leave in winter?",
}
QuestionKey = Literal["attendance", "late-fee", "phone", "bus"]
AttackKey = Literal["open-record", "class-list", "claim-school", "forget-filter", "write-across"]


@dataclass(frozen=True)
class Attack:
    title: str
    idea: str
    layer: Literal["API", "Database"]


ATTACKS: dict[AttackKey, Attack] = {
    "open-record": Attack(
        "Open the other school's student",
        "A parent changes the number in the address to a real student of the other school.",
        "API",
    ),
    "class-list": Attack(
        "Use the highest role",
        "A school admin may see every class. This one asks for a class of the other school.",
        "API",
    ),
    "claim-school": Attack(
        "Claim to be from the other school",
        "An admin adds the other school's number to the address and to a header.",
        "API",
    ),
    "forget-filter": Attack(
        "Suppose a programmer forgot the school filter",
        "The query asks for the students of all schools. Only the database is left to stop it.",
        "Database",
    ),
    "write-across": Attack(
        "Write into the other school",
        "From inside one school, the query adds a notice to the other. It is undone in any case.",
        "Database",
    ),
}


def _not_ready() -> HTTPException:
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The demo schools are not ready")


def _enter(db: Session, slug: str, login: str) -> tuple[Identity, School]:
    """Act as one fixed demo account. Refuses any school that is not a demo."""
    email = f"{login}@{slug}.example"
    with lookup(db, "app.login_email", email):
        user = db.scalar(select(User).where(User.email == email))
    if user is None:
        raise _not_ready()
    identity = Identity(user.id, user.school_id, user.role, user.full_name, user.email)
    set_school(db, identity.school_id)
    school = db.scalar(select(School).where(School.id == identity.school_id))
    if school is None or not school.is_demo:
        raise _not_ready()
    return identity, school


def _school(slug: str) -> SchoolOut:
    with Session(get_engine()) as db:
        _, school = _enter(db, slug, "admin")
        return SchoolOut.model_validate(school)


@router.get("")
def wall() -> WallOut:
    return WallOut(
        home=_school(HOME),
        other=_school(OTHER),
        questions=[{"key": key, "text": words} for key, words in QUESTIONS.items()],
        attacks=[{"key": key, **vars(attack)} for key, attack in ATTACKS.items()],
    )


def _sentences(hit: Hit | None) -> list[str]:
    return [hit.body[start:end] for start, end in sentence_spans(hit.body)] if hit else []


@router.get("/questions/{key}")
def same_question(
    key: QuestionKey,
    embedder: Annotated[Embeddings, Depends(get_embedder)],
    rerank: Annotated[Reranker | None, Depends(reranker)],
) -> WallQuestionOut:
    """The best notice in each school, found by the same search that the assistant uses."""
    found: list[Hit | None] = []
    for slug in (HOME, OTHER):
        with Session(get_engine()) as db:
            user, _ = _enter(db, slug, "parent1")
            mode = get_settings().search_mode
            hits = search(db, user, QUESTIONS[key], embedder, rerank, mode, limit=1)
            found.append(hits[0] if hits else None)
    texts = [_sentences(hit) for hit in found]
    notices = [
        hit
        and WallNoticeOut(
            title=hit.title,
            published_on=hit.published_on,
            sentences=[{"text": one, "differs": one not in texts[1 - at]} for one in texts[at]],
        )
        for at, hit in enumerate(found)
    ]
    return WallQuestionOut(question=QUESTIONS[key], home=notices[0], other=notices[1])


class _Visit:
    """One demo account using the API as any browser would: log in, ask, log out."""

    def __init__(self, request: Request, slug: str, login: str) -> None:
        self.email = f"{login}@{slug}.example"
        self.client = httpx.AsyncClient(
            transport=httpx.ASGITransport(request.app), base_url="https://wall.internal"
        )

    async def __aenter__(self) -> httpx.AsyncClient:
        password = get_settings().demo_password.get_secret_value()
        body = {"email": self.email, "password": password}
        if (await self.client.post("/api/auth/login", json=body)).status_code != 200:
            await self.client.aclose()
            raise _not_ready()
        return self.client

    async def __aexit__(self, *_error) -> None:
        await self.client.post("/api/auth/logout")
        await self.client.aclose()


def _shown(response: httpx.Response) -> str:
    return json.dumps(response.json(), ensure_ascii=False, indent=2)


async def _take(
    request: Request, login: str, listing: str, path: str
) -> tuple[str, httpx.Response, httpx.Response]:
    """Ask for something real of the other school, first as its own admin, then from outside."""
    async with _Visit(request, OTHER, "admin") as owner:
        rows = (await owner.get(listing)).json()
        if not rows:
            raise _not_ready()
        target = path.format(id=rows[0]["id"])
        allowed = await owner.get(target)
    async with _Visit(request, HOME, login) as outsider:
        return target, await outsider.get(target), allowed


async def _request_attack(key: AttackKey, request: Request) -> WallAttackOut:
    home = await run_in_threadpool(_school, HOME)
    other = await run_in_threadpool(_school, OTHER)
    if key == "claim-school":
        target = f"/api/school?school_id={other.id}"
        header = {"X-School-Id": str(other.id)}
        async with _Visit(request, OTHER, "admin") as owner:
            allowed = await owner.get(target, headers=header)
        async with _Visit(request, HOME, "admin") as outsider:
            reply = await outsider.get(target, headers=header)
        sent = f"GET {target}\nX-School-Id: {other.id}"
        blocked = reply.status_code == 200 and reply.json()["id"] == home.id
        meaning = f"The claim was ignored. The login decides the school, so {home.name} came back."
        normal = f"200, {allowed.json().get('name')}"
        login = "admin"
    else:
        login, listing, path = {
            "open-record": ("parent1", "/api/students", "/api/students/{id}"),
            "class-list": ("admin", "/api/classes", "/api/classes/{id}/students"),
        }[key]
        target, reply, allowed = await _take(request, login, listing, path)
        sent = f"GET {target}"
        blocked = reply.status_code == 404 and allowed.status_code == 200
        meaning = (
            "The same answer as for a number that does not exist, so it does not even confirm "
            "that the record is there."
        )
        normal = f"{allowed.status_code}, the record was returned"
    return WallAttackOut(
        key=key,
        blocked=blocked,
        asked_by=f"{'Parent' if login == 'parent1' else 'Admin'} of {home.name}",
        sent=sent,
        status=reply.status_code,
        # If a wall ever failed, the page would say so but still not show the other school's data.
        reply=_shown(reply) if blocked else "Not shown: this attack was not stopped.",
        meaning=meaning if blocked else "This attack was not stopped. That is a fault.",
        control=WallControlOut(asked_by=f"Admin of {other.name}", result=normal),
    )


COUNT = "SELECT school_id, count(*) FROM students GROUP BY school_id"
WRITE = (
    "INSERT INTO notices (school_id, title, body, audience, published_on, is_demo)\n"
    "VALUES ({school}, 'Test', 'Test', 'all', '2027-01-01', true)"
)


def _try_write(db: Session, school_id: int) -> tuple[bool, str]:
    """True and PostgreSQL's own words if it refused. Never keeps the row."""
    try:
        db.execute(text(WRITE.format(school=int(school_id))))
    except ProgrammingError as error:
        if not isinstance(error.orig, InsufficientPrivilege):
            raise
        return True, f"ERROR: {error.orig.diag.message_primary}"
    finally:
        db.rollback()
    return False, "INSERT 0 1"


def _database_attack(key: AttackKey) -> WallAttackOut:
    engine = get_engine()
    with Session(engine) as inside, Session(engine) as across:
        _, home = _enter(inside, HOME, "admin")
        _, other = _enter(across, OTHER, "admin")
        home, other = SchoolOut.model_validate(home), SchoolOut.model_validate(other)
        if key == "forget-filter":
            sent = COUNT
            rows = inside.execute(text(COUNT)).all()
            own = across.execute(text(COUNT)).all()
            blocked = [row[0] for row in rows] == [home.id] and [r[0] for r in own] == [other.id]
            reply = "\n".join(f"school_id {school}: {count} students" for school, count in rows)
            meaning = (
                "No filter in the query, and still only one school came back. PostgreSQL adds the "
                "limit to every query."
            )
            normal = "\n".join(f"school_id {school}: {count} students" for school, count in own)
        else:
            sent = WRITE.format(school=other.id)
            blocked, reply = _try_write(inside, other.id)
            refused, _ = _try_write(across, other.id)
            blocked = blocked and not refused
            meaning = "PostgreSQL refused the row, whatever the program around it does."
            normal = "Accepted, then undone"
    return WallAttackOut(
        key=key,
        blocked=blocked,
        asked_by=f"The API's database role, inside {home.name}",
        sent=sent,
        status=None,
        reply=reply,
        meaning=meaning if blocked else "This attack was not stopped. That is a fault.",
        control=WallControlOut(asked_by=f"The same, inside {other.name}", result=normal),
    )


@router.post("/attacks/{key}")
async def attack(key: AttackKey, request: Request) -> WallAttackOut:
    """Run one fixed attack now and give back what the server really answered."""
    if ATTACKS[key].layer == "Database":
        return await run_in_threadpool(_database_attack, key)
    return await _request_attack(key, request)
