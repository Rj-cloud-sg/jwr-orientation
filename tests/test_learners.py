import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.security import verify_access_code
from app.services.auth import authenticate
from app.services.learners import LearnerExistsError, create_learner


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def test_created_learner_can_log_in(db):
    create_learner(db, "DEMO-1", "654321", "Demo Learner")
    learner = authenticate(db, "DEMO-1", "654321")
    assert learner.full_name == "Demo Learner"


def test_access_code_is_stored_hashed(db):
    learner = create_learner(db, "DEMO-1", "654321")
    assert learner.access_code_hash != "654321"
    assert verify_access_code("654321", learner.access_code_hash)


def test_name_is_optional(db):
    assert create_learner(db, "DEMO-1", "654321").full_name is None


def test_duplicate_employee_number_is_rejected(db):
    create_learner(db, "DEMO-1", "654321")
    with pytest.raises(LearnerExistsError):
        create_learner(db, "DEMO-1", "111111")