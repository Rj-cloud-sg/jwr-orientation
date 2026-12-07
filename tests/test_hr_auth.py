import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.services.hr_auth import HrUserExistsError, authenticate_hr, create_hr_user


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_created_hr_user_can_log_in(db):
    create_hr_user(db, "hr-demo", "hr-password-1", "Demo HR")
    assert authenticate_hr(db, "hr-demo", "hr-password-1").full_name == "Demo HR"


def test_password_is_stored_hashed(db):
    user = create_hr_user(db, "hr-demo", "hr-password-1")
    assert user.password_hash != "hr-password-1"


def test_wrong_password_and_unknown_user_both_return_none(db):
    create_hr_user(db, "hr-demo", "hr-password-1")
    assert authenticate_hr(db, "hr-demo", "wrong") is None
    assert authenticate_hr(db, "nobody", "hr-password-1") is None


def test_duplicate_username_is_rejected(db):
    create_hr_user(db, "hr-demo", "hr-password-1")
    with pytest.raises(HrUserExistsError):
        create_hr_user(db, "hr-demo", "other-password")
