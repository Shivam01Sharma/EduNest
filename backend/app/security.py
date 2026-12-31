import datetime as dt
import hashlib
import secrets
from dataclasses import dataclass
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Cookie, Depends, HTTPException, status
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import get_db, lookup, set_school
from app.models import Role, User, UserSession

COOKIE = "edunest_session"
hasher = PasswordHasher()
# Checked when the email is unknown, so timing does not reveal which emails exist.
_DUMMY_HASH = hasher.hash(secrets.token_urlsafe(16))

Db = Annotated[Session, Depends(get_db)]


@dataclass(frozen=True)
class Identity:
    """Who is asking. Built only from the session cookie, never from request data."""

    user_id: int
    school_id: int
    role: Role
    full_name: str
    email: str


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _now() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def _identity(user: User) -> Identity:
    return Identity(user.id, user.school_id, user.role, user.full_name, user.email)


def log_in(db: Session, email: str, password: str) -> tuple[Identity, str] | None:
    email = email.strip().lower()
    with lookup(db, "app.login_email", email):
        user = db.scalar(select(User).where(User.email == email))
    try:
        hasher.verify(user.password_hash if user else _DUMMY_HASH, password)
    except (VerificationError, InvalidHashError):
        return None
    if user is None or not user.is_active:
        return None
    identity = _identity(user)
    set_school(db, identity.school_id)
    db.execute(
        delete(UserSession).where(
            UserSession.user_id == identity.user_id, UserSession.expires_at <= _now()
        )
    )
    token = secrets.token_urlsafe(32)
    db.add(
        UserSession(
            school_id=identity.school_id,
            user_id=identity.user_id,
            token_hash=_hash_token(token),
            expires_at=_now() + dt.timedelta(hours=get_settings().session_hours),
        )
    )
    db.commit()
    return identity, token


def log_out(db: Session, token: str) -> None:
    db.execute(delete(UserSession).where(UserSession.token_hash == _hash_token(token)))
    db.commit()


def current_user(
    db: Db, token: Annotated[str | None, Cookie(alias=COOKIE, include_in_schema=False)] = None
) -> Identity:
    denied = HTTPException(status.HTTP_401_UNAUTHORIZED, "Please log in")
    if not token:
        raise denied
    token_hash = _hash_token(token)
    with lookup(db, "app.session_hash", token_hash):
        session = db.scalar(
            select(UserSession).where(
                UserSession.token_hash == token_hash, UserSession.expires_at > _now()
            )
        )
    if session is None:
        raise denied
    set_school(db, session.school_id)
    user = db.scalar(
        select(User).where(
            User.id == session.user_id, User.school_id == session.school_id, User.is_active
        )
    )
    if user is None:
        raise denied
    return _identity(user)


CurrentUser = Annotated[Identity, Depends(current_user)]


def require(*roles: Role):
    def check(user: CurrentUser) -> Identity:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role cannot do this")
        return user

    return check


AdminUser = Annotated[Identity, Depends(require(Role.admin))]
StaffUser = Annotated[Identity, Depends(require(Role.admin, Role.teacher))]
