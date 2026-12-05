import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Attempt, Learner
from app.services.attempts import submit_attempt
from app.services.content import answer_key, load_scenario
from app.services.grading import InvalidSubmissionError

KEY = answer_key(load_scenario("scenario-1"))


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Learner(employee_number="TEST-1", access_code_hash="x"))
        session.commit()
        yield session


def learner_id(db):
    return db.scalars(select(Learner.id)).one()


def test_perfect_attempt_is_saved(db):
    attempt, result = submit_attempt(db, learner_id(db), "scenario-1", dict(KEY))
    assert result.perfect
    row = db.scalars(select(Attempt)).one()
    assert (row.correct, row.total, row.pass_threshold_used) == (5, 5, 0.8)
    assert row.id == attempt.id


def test_invalid_submission_saves_nothing(db):
    with pytest.raises(InvalidSubmissionError):
        submit_attempt(db, learner_id(db), "scenario-1", {"q1": "B"})
    assert db.scalars(select(Attempt)).all() == []


def test_retries_are_appended_not_overwritten(db):
    wrong = dict(KEY, q5="Z")
    submit_attempt(db, learner_id(db), "scenario-1", wrong)
    submit_attempt(db, learner_id(db), "scenario-1", dict(KEY))
    rows = db.scalars(select(Attempt).order_by(Attempt.id)).all()
    assert [r.correct for r in rows] == [4, 5]