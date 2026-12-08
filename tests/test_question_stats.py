from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Attempt, Learner
from app.services.content import answer_key, list_scenario_ids, load_scenario
from app.services.question_stats import question_stats

SCENARIO = load_scenario("scenario-1")
KEY = answer_key(SCENARIO)
START = datetime(2026, 12, 1, tzinfo=timezone.utc)


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def add_learner(db, number):
    learner = Learner(employee_number=number, access_code_hash="x")
    db.add(learner)
    db.commit()
    return learner


def add_attempt(db, learner, answers, minutes=0):
    db.add(
        Attempt(
            learner_id=learner.id,
            scenario_id="scenario-1",
            correct=0,
            total=5,
            pass_threshold_used=0.8,
            answers=answers,
            submitted_at=START + timedelta(minutes=minutes),
        )
    )
    db.commit()


def by_id(stats):
    return {s.question_id: s for s in stats}


def wrong(letter):
    return "A" if letter != "A" else "B"


def test_no_attempts_gives_no_rates(db):
    stats = question_stats(db, SCENARIO)
    assert len(stats) == 5
    assert all(s.answered == 0 and s.miss_rate is None for s in stats)


def test_miss_rate_counts_learners_who_missed_the_question(db):
    one, two = add_learner(db, "E-1"), add_learner(db, "E-2")
    add_attempt(db, one, dict(KEY, q1=wrong(KEY["q1"])))
    add_attempt(db, two, dict(KEY))
    q1 = by_id(question_stats(db, SCENARIO))["q1"]
    assert (q1.answered, q1.missed, q1.miss_rate) == (2, 1, 0.5)
    assert by_id(question_stats(db, SCENARIO))["q2"].miss_rate == 0.0


def test_only_the_first_attempt_of_each_learner_counts(db):
    learner = add_learner(db, "E-1")
    add_attempt(db, learner, dict(KEY, q1=wrong(KEY["q1"])), minutes=0)  # first: missed
    add_attempt(db, learner, dict(KEY), minutes=10)  # retry: correct
    q1 = by_id(question_stats(db, SCENARIO))["q1"]
    assert (q1.answered, q1.missed) == (1, 1)


def test_attempts_without_stored_answers_are_ignored(db):
    add_attempt(db, add_learner(db, "E-1"), None)
    assert question_stats(db, SCENARIO)[0].answered == 0


def test_most_missed_question_comes_first(db):
    learner = add_learner(db, "E-1")
    add_attempt(db, learner, dict(KEY, q4=wrong(KEY["q4"])))
    stats = question_stats(db, SCENARIO)
    assert stats[0].question_id == "q4" and stats[0].miss_rate == 1.0


def test_list_scenario_ids_finds_the_content_files():
    assert "scenario-1" in list_scenario_ids()
