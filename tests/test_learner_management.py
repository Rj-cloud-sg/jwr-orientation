import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.services.auth import authenticate
from app.services.learners import (
    LearnerExistsError,
    LearnerNotFoundError,
    register_learner,
    reset_access_code,
)


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_registered_learner_can_log_in_with_the_returned_code(db):
    learner, code = register_learner(db, "E-100", "Test Person")
    assert authenticate(db, "E-100", code).id == learner.id


def test_login_ignores_case_and_spaces(db):
    _, code = register_learner(db, "E-100", "Test Person")
    assert authenticate(db, "E-100", f" {code.lower()} ") is not None


def test_plain_code_is_not_stored(db):
    learner, code = register_learner(db, "E-100", "Test Person")
    assert code not in learner.access_code_hash


def test_duplicate_employee_number_is_rejected(db):
    register_learner(db, "E-100", "Test Person")
    with pytest.raises(LearnerExistsError):
        register_learner(db, "E-100", "Someone Else")


def test_reset_replaces_the_old_code(db):
    learner, old = register_learner(db, "E-100", "Test Person")
    _, new = reset_access_code(db, learner.id)
    assert new != old
    assert authenticate(db, "E-100", old) is None
    assert authenticate(db, "E-100", new) is not None


def test_reset_unknown_learner(db):
    with pytest.raises(LearnerNotFoundError):
        reset_access_code(db, 999)
