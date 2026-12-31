"""Risk scores with reasons. Admins see their school, teachers their own classes.
Parents are refused before anything is looked up, so the answer gives no hint."""

from fastapi import APIRouter

from app import services
from app.schemas import RiskOut
from app.security import Db, StaffUser

router = APIRouter(tags=["risk"])


@router.get("/students/{student_id}/risk")
def student_risk(student_id: int, user: StaffUser, db: Db) -> RiskOut:
    return services.student_risk(db, user, student_id)


@router.get("/classes/{class_id}/risk")
def class_risk(class_id: int, user: StaffUser, db: Db) -> list[RiskOut]:
    """Everyone in the class who has a record, highest score first."""
    return services.class_risk(db, user, class_id)
