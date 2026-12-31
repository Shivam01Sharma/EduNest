from fastapi import APIRouter, FastAPI
from sqlalchemy import text

from app.routers import ask, auth, notices, records, risk, school
from app.security import Db

app = FastAPI(title="EduNest API", version="0.1.0")
api = APIRouter(prefix="/api")
for module in (auth, school, records, notices, risk, ask):
    api.include_router(module.router)
app.include_router(api)


@app.get("/health", tags=["health"])
def health(db: Db) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
