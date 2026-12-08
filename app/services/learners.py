from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Learner
from app.security import hash_access_code
from app.services.access_codes import generate_access_code, normalize_access_code


class LearnerExistsError(Exception):
    """Raised when a learner with that employee number already exists."""


class LearnerNotFoundError(Exception):
    """Raised when no learner has the given id."""


def create_learner(
    db: Session, employee_number: str, access_code: str, full_name: str | None = None
) -> Learner:
    exists = db.scalars(select(Learner.id).where(Learner.employee_number == employee_number)).first()
    if exists is not None:
        raise LearnerExistsError(employee_number)
    learner = Learner(
        employee_number=employee_number,
        access_code_hash=hash_access_code(normalize_access_code(access_code)),
        full_name=full_name,
    )
    db.add(learner)
    db.commit()
    return learner


def register_learner(db: Session, employee_number: str, full_name: str) -> tuple[Learner, str]:
    """Create a learner with a generated code. The plain code is returned once
    and never stored, so it can't be shown again (use reset_access_code)."""
    code = generate_access_code()
    learner = create_learner(db, employee_number, code, full_name)
    return learner, code


def reset_access_code(db: Session, learner_id: int) -> tuple[Learner, str]:
    learner = db.get(Learner, learner_id)
    if learner is None:
        raise LearnerNotFoundError(learner_id)
    code = generate_access_code()
    learner.access_code_hash = hash_access_code(code)
    db.commit()
    return learner, code
