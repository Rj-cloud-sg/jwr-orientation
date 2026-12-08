from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Attempt, Learner
from app.services.hr import hr_summary


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def add_learner(db, number, name=None):
    learner = Learner(employee_number=number, access_code_hash="x", full_name=name)
    db.add(learner)
    db.commit()
    return learner


def add_attempt(db, learner, scenario="scenario-1", correct=5):
    db.add(
        Attempt(
            learner_id=learner.id,
            scenario_id=scenario,
            correct=correct,
            total=5,
            pass_threshold_used=0.8,
            submitted_at=datetime(2026, 12, 1, tzinfo=timezone.utc),
        )
    )
    db.commit()


def test_learner_with_no_attempts_is_listed_as_not_started(db):
    add_learner(db, "E-1", "Test Person")
    (row,) = hr_summary(db, ["scenario-1"])
    assert row.started is False
    assert row.attempts == 0
    assert row.best_correct is None and row.last_attempt_at is None
    assert row.passed is False and row.perfect is False
    assert row.full_name == "Test Person"


def test_without_scenario_ids_only_attempted_rows_appear(db):
    add_learner(db, "E-1")
    assert hr_summary(db) == []


def test_started_and_not_started_learners_appear_together_in_order(db):
    done = add_learner(db, "E-2")
    add_learner(db, "E-1")
    add_attempt(db, done)
    rows = hr_summary(db, ["scenario-1"])
    assert [(r.employee_number, r.started) for r in rows] == [("E-1", False), ("E-2", True)]


def test_not_started_is_worked_out_per_scenario(db):
    learner = add_learner(db, "E-1")
    add_attempt(db, learner, scenario="scenario-1")
    rows = hr_summary(db, ["scenario-1", "scenario-2"])
    assert [(r.scenario_id, r.started) for r in rows] == [("scenario-1", True), ("scenario-2", False)]


def test_rows_carry_the_learner_id_so_hr_can_act_on_them(db):
    started = add_learner(db, "E-1")
    idle = add_learner(db, "E-2")
    add_attempt(db, started)
    ids = {r.employee_number: r.learner_id for r in hr_summary(db, ["scenario-1"])}
    assert ids == {"E-1": started.id, "E-2": idle.id}
