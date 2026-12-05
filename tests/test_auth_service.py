import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Learner
from app.security import hash_access_code
from app.services.auth import authenticate


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Learner(employee_number="TEST-1", access_code_hash=hash_access_code("123456")))
        session.commit()
        yield session


def test_correct_code_returns_learner(db):
    assert authenticate(db, "TEST-1", "123456").employee_number == "TEST-1"


def test_wrong_code_returns_none(db):
    assert authenticate(db, "TEST-1", "000000") is None


def test_unknown_employee_returns_none(db):
    assert authenticate(db, "NOPE", "123456") is None