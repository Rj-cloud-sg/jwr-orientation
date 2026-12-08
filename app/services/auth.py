from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Learner
from app.security import verify_access_code
from app.services.access_codes import normalize_access_code


def authenticate(db: Session, employee_number: str, access_code: str) -> Learner | None:
    """Return the learner if the code matches, otherwise None.

    Unknown employee and wrong code both return None, so a caller can't
    use the response to discover which employee numbers exist.
    """
    learner = db.scalars(select(Learner).where(Learner.employee_number == employee_number)).one_or_none()
    if learner is None or not verify_access_code(normalize_access_code(access_code), learner.access_code_hash):
        return None
    return learner
