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
from app.models import Level, Role, User, UserSession

COOKIE = "edunest_session"
hasher = PasswordHasher()
_CLEAR = "abcdefghjkmnpqrstuvwxyz23456789"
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
    email: str | None
    level: Level | None = None
    login_name: str = ""
    must_change_password: bool = False
    is_fixed: bool = False

    @property
    def leads(self) -> bool:
        """May read the whole school: admin, principal and vice principal."""
        return self.role is Role.admin or (self.role is Role.teacher and self.level is not None)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _now() -> dt.datetime:
    return dt.datetime.now(dt.UTC)


def _identity(user: User) -> Identity:
    return Identity(
        user.id,
        user.school_id,
        user.role,
        user.full_name,
        user.email,
        user.level,
        user.login_name,
        user.must_change_password,
        user.is_fixed,
    )


def starting_password() -> str:
    """Random, about 59 bits, without letters and digits that look alike."""
    return "-".join("".join(secrets.choice(_CLEAR) for _ in range(4)) for _ in range(3))


def log_in(db: Session, name: str, password: str) -> tuple[Identity, str] | None:
    """name is an email or a login name such as neem-0142."""
    name = name.strip().lower()
    by_email = "@" in name
    column = User.email if by_email else User.login_name
    with lookup(db, "app.login_email" if by_email else "app.login_name", name):
        user = db.scalar(select(User).where(column == name))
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


def session_user(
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


# Also someone who still has the starting password. Only for choosing a new one and logging out.
SessionUser = Annotated[Identity, Depends(session_user)]


def current_user(user: SessionUser) -> Identity:
    if user.must_change_password:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Choose your own password first")
    return user


CurrentUser = Annotated[Identity, Depends(current_user)]


def end_sessions(db: Session, user_id: int, keep: str | None = None) -> None:
    """Logs a user out everywhere. keep is the token of the one session that may stay."""
    query = delete(UserSession).where(UserSession.user_id == user_id)
    if keep:
        query = query.where(UserSession.token_hash != _hash_token(keep))
    db.execute(query)


def right_password(user: User, password: str) -> bool:
    try:
        return hasher.verify(user.password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def require(*roles: Role):
    def check(user: CurrentUser) -> Identity:
        if user.role not in roles:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role cannot do this")
        return user

    return check


AdminUser = Annotated[Identity, Depends(require(Role.admin))]
StaffUser = Annotated[Identity, Depends(require(Role.admin, Role.teacher))]


def leader(user: StaffUser) -> Identity:
    if not user.leads:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Your role cannot do this")
    return user


LeaderUser = Annotated[Identity, Depends(leader)]  # reads the whole school
