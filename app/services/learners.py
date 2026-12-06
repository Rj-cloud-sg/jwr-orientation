from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Learner
from app.security import hash_access_code


class LearnerExistsError(Exception):
    """Raised when a learner with that employee number already exists."""


def create_learner(
    db: Session, employee_number: str, access_code: str, full_name: str | None = None
) -> Learner:
    exists = db.scalars(select(Learner.id).where(Learner.employee_number == employee_number)).first()
    if exists is not None:
        raise LearnerExistsError(employee_number)
    learner = Learner(
        employee_number=employee_number,
        access_code_hash=hash_access_code(access_code),
        full_name=full_name,
    )
    db.add(learner)
    db.commit()
    return learner