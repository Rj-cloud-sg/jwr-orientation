import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Attempt, Learner
from app.services.attempts import (
    AttemptNotFoundError,
    ReviewUnavailableError,
    get_attempt_review,
    submit_attempt,
)
from app.services.content import answer_key, load_scenario

KEY = answer_key(load_scenario("scenario-1"))


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all(
            [
                Learner(employee_number="TEST-1", access_code_hash="x"),
                Learner(employee_number="TEST-2", access_code_hash="x"),
            ]
        )
        session.commit()
        yield session


def test_submitted_answers_are_saved(db):
    attempt, _ = submit_attempt(db, 1, "scenario-1", dict(KEY, q5="C"))
    assert attempt.answers["q5"] == "C"


def test_owner_can_read_the_review(db):
    attempt, _ = submit_attempt(db, 1, "scenario-1", dict(KEY, q5="C"))
    _, review = get_attempt_review(db, 1, attempt.id)
    assert [item.question_id for item in review] == ["q5"]
    assert review[0].your_answer == "C"


def test_another_learners_attempt_looks_like_it_does_not_exist(db):
    attempt, _ = submit_attempt(db, 1, "scenario-1", dict(KEY))
    with pytest.raises(AttemptNotFoundError):
        get_attempt_review(db, 2, attempt.id)


def test_unknown_attempt_is_not_found(db):
    with pytest.raises(AttemptNotFoundError):
        get_attempt_review(db, 1, 999)


def test_attempt_without_saved_answers_has_no_review(db):
    old = Attempt(learner_id=1, scenario_id="scenario-1", correct=5, total=5, pass_threshold_used=0.8)
    db.add(old)
    db.commit()
    with pytest.raises(ReviewUnavailableError):
        get_attempt_review(db, 1, old.id)