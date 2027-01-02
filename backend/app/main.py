from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app.changes import words_for
from app.routers import (
    ask,
    assistant,
    auth,
    building,
    early_bell,
    notices,
    people,
    records,
    risk,
    school,
    timetable,
    wall,
)
from app.security import Db

app = FastAPI(title="EduNest API", version="0.1.0")
api = APIRouter(prefix="/api")
for module in (
    auth,
    people,
    school,
    building,
    timetable,
    records,
    notices,
    risk,
    early_bell,
    ask,
    assistant,
    wall,
):
    api.include_router(module.router)
app.include_router(api)


@app.exception_handler(IntegrityError)
def refused_by_the_database(_request: Request, error: IntegrityError) -> JSONResponse:
    """A rule that only the database can keep, such as an ID limit, in words. Others are faults."""
    if (words := words_for(error)) is None:
        raise error
    return JSONResponse({"detail": words}, status_code=409)


@app.get("/health", tags=["health"])
def health(db: Db) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
