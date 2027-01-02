from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Request, Response, status
from sqlalchemy import select

from app import security
from app.config import get_settings
from app.limits import LoginLimit
from app.models import User
from app.schemas import LoginIn, MeOut
from app.schemas_school import PasswordIn
from app.security import COOKIE, Db, SessionUser

router = APIRouter(prefix="/auth", tags=["auth"])
login_limit = LoginLimit()


def _cookie_options() -> dict:
    return {
        "httponly": True,
        "secure": get_settings().cookie_secure,
        "samesite": "lax",
        "path": "/",
    }


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Db) -> MeOut:
    name, address = body.email.strip().lower(), request.client.host if request.client else ""
    login_limit.start(name, address)
    result = security.log_in(db, name, body.password)
    if result is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong login name or password")
    login_limit.right(name, address)
    identity, token = result
    response.set_cookie(
        COOKIE, token, max_age=get_settings().session_hours * 3600, **_cookie_options()
    )
    return MeOut.model_validate(identity)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    _user: SessionUser,
    db: Db,
    token: Annotated[str, Cookie(alias=COOKIE, include_in_schema=False)],
) -> None:
    security.log_out(db, token)
    response.delete_cookie(COOKIE, **_cookie_options())


@router.get("/me")
def me(user: SessionUser) -> MeOut:
    return MeOut.model_validate(user)


@router.post("/password", status_code=status.HTTP_204_NO_CONTENT)
def change_password(
    body: PasswordIn,
    request: Request,
    user: SessionUser,
    db: Db,
    token: Annotated[str, Cookie(alias=COOKIE, include_in_schema=False)],
) -> None:
    """Choose a new password. All other sessions of this login end."""
    if user.is_fixed:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "The password of a one-click demo account cannot be changed"
        )
    address = request.client.host if request.client else ""
    login_limit.start(user.login_name, address)
    row = db.scalars(
        select(User).where(User.school_id == user.school_id, User.id == user.user_id)
    ).one()
    if not security.right_password(row, body.current):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "The present password is wrong")
    login_limit.right(user.login_name, address)
    if body.new == body.current or body.new.lower() in (row.login_name, row.email):
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            "Choose a password that is new and not your login name",
        )
    row.password_hash, row.must_change_password = security.hasher.hash(body.new), False
    security.end_sessions(db, row.id, keep=token)
    db.commit()
