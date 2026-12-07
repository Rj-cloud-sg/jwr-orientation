from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import HrUser
from app.security import hash_access_code, verify_access_code

# Note: hash_access_code / verify_access_code are the same Argon2 helpers used for
# learners. They hash any secret, so HR passwords use them too.


class HrUserExistsError(Exception):
    """Raised when an HR user with that username already exists."""


def create_hr_user(
    db: Session, username: str, password: str, full_name: str | None = None
) -> HrUser:
    exists = db.scalars(select(HrUser.id).where(HrUser.username == username)).first()
    if exists is not None:
        raise HrUserExistsError(username)
    user = HrUser(username=username, password_hash=hash_access_code(password), full_name=full_name)
    db.add(user)
    db.commit()
    return user


def authenticate_hr(db: Session, username: str, password: str) -> HrUser | None:
    """Return the HR user if the password matches, otherwise None (same for unknown usernames)."""
    user = db.scalars(select(HrUser).where(HrUser.username == username)).one_or_none()
    if user is None or not verify_access_code(password, user.password_hash):
        return None
    return user
