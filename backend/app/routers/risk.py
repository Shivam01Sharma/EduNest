"""Risk scores with reasons. Admins see their school, teachers their own classes.
Parents are refused before anything is looked up, so the answer gives no hint."""

from fastapi import APIRouter
from sqlalchemy import select

from app import scope
from app.models import RiskRecord, SchoolClass, Student
from app.risk import NOTE, assess
from app.schemas import RiskOut
from app.security import Db, StaffUser

router = APIRouter(tags=["risk"])


def _answers(records: list[RiskRecord]) -> list[RiskOut]:
    results = assess([record.features for record in records])
    return [
        RiskOut(
            student_id=record.student_id,
            score=result.score,
            flagged=result.flagged,
            signals=result.signals,
            as_of_day=record.as_of_day,
            model_version=result.model_version,
            is_demo=record.is_demo,
            data_label=record.source,
            note=NOTE,
        )
        for record, result in zip(records, results, strict=True)
    ]


@router.get("/students/{student_id}/risk")
def student_risk(student_id: int, user: StaffUser, db: Db) -> RiskOut:
    scope.get_or_404(db, scope.students(user).where(Student.id == student_id))
    record = scope.get_or_404(
        db,
        select(RiskRecord).where(
            RiskRecord.school_id == user.school_id, RiskRecord.student_id == student_id
        ),
    )
    return _answers([record])[0]


@router.get("/classes/{class_id}/risk")
def class_risk(class_id: int, user: StaffUser, db: Db) -> list[RiskOut]:
    """Everyone in the class who has a record, highest score first."""
    scope.get_or_404(db, scope.classes(user).where(SchoolClass.id == class_id))
    records = db.scalars(
        select(RiskRecord)
        .join(Student, Student.id == RiskRecord.student_id)
        .where(RiskRecord.school_id == user.school_id, Student.class_id == class_id)
        .order_by(Student.roll_no)
    ).all()
    return sorted(_answers(list(records)), key=lambda answer: -answer.score)
