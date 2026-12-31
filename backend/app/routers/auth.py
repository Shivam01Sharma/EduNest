from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Response, status

from app import security
from app.config import get_settings
from app.schemas import LoginIn, MeOut
from app.security import COOKIE, CurrentUser, Db

router = APIRouter(prefix="/auth", tags=["auth"])


def _cookie_options() -> dict:
    return {
        "httponly": True,
        "secure": get_settings().cookie_secure,
        "samesite": "lax",
        "path": "/",
    }


@router.post("/login")
def login(body: LoginIn, response: Response, db: Db) -> MeOut:
    result = security.log_in(db, body.email, body.password)
    if result is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Wrong email or password")
    identity, token = result
    response.set_cookie(
        COOKIE, token, max_age=get_settings().session_hours * 3600, **_cookie_options()
    )
    return MeOut.model_validate(identity)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    _user: CurrentUser,
    db: Db,
    token: Annotated[str, Cookie(alias=COOKIE, include_in_schema=False)],
) -> None:
    security.log_out(db, token)
    response.delete_cookie(COOKIE, **_cookie_options())


@router.get("/me")
def me(user: CurrentUser) -> MeOut:
    return MeOut.model_validate(user)
