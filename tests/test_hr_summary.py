from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Attempt, Learner
from app.services.grading import grade_quiz
from app.services.hr import hr_summary

START = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


def add_learner(db, employee_number, full_name=None):
    learner = Learner(employee_number=employee_number, access_code_hash="x", full_name=full_name)
    db.add(learner)
    db.commit()
    return learner


def add_attempt(db, learner, correct, minutes, threshold=0.8, total=5, scenario="scenario-1"):
    db.add(
        Attempt(
            learner_id=learner.id,
            scenario_id=scenario,
            correct=correct,
            total=total,
            pass_threshold_used=threshold,
            submitted_at=START + timedelta(minutes=minutes),
        )
    )
    db.commit()


def test_no_attempts_gives_no_rows(db):
    add_learner(db, "TEST-1")
    assert hr_summary(db) == []


def test_best_and_latest_are_different_attempts(db):
    learner = add_learner(db, "TEST-1", "Demo Learner")
    add_attempt(db, learner, correct=5, minutes=0)
    add_attempt(db, learner, correct=4, minutes=10)
    (row,) = hr_summary(db)
    assert row.attempts == 2
    assert (row.best_correct, row.best_total) == (5, 5)
    assert (row.latest_correct, row.latest_total) == (4, 5)
    assert row.passed and row.perfect
    assert row.full_name == "Demo Learner"


def test_only_failures_is_not_passed(db):
    learner = add_learner(db, "TEST-1")
    add_attempt(db, learner, correct=2, minutes=0)
    add_attempt(db, learner, correct=3, minutes=10)
    (row,) = hr_summary(db)
    assert not row.passed and not row.perfect
    assert (row.best_correct, row.latest_correct) == (3, 3)


def test_an_old_pass_survives_a_higher_pass_mark(db):
    learner = add_learner(db, "TEST-1")
    add_attempt(db, learner, correct=3, minutes=0, threshold=0.6)  # passed under the old mark
    (row,) = hr_summary(db)
    assert row.passed


def test_attempt_is_judged_by_its_own_threshold(db):
    learner = add_learner(db, "TEST-1")
    add_attempt(db, learner, correct=4, minutes=0, threshold=0.9)  # 80% against a 90% mark
    (row,) = hr_summary(db)
    assert not row.passed


def test_each_learner_and_scenario_gets_its_own_row_in_order(db):
    a = add_learner(db, "TEST-1")
    b = add_learner(db, "TEST-2")
    add_attempt(db, b, correct=5, minutes=0)
    add_attempt(db, a, correct=4, minutes=1, scenario="scenario-2")
    add_attempt(db, a, correct=4, minutes=2)
    rows = hr_summary(db)
    assert [(r.employee_number, r.scenario_id) for r in rows] == [
        ("TEST-1", "scenario-1"),
        ("TEST-1", "scenario-2"),
        ("TEST-2", "scenario-1"),
    ]


@pytest.mark.parametrize("correct", range(0, 6))
def test_sql_pass_rule_agrees_with_the_grader(db, correct):
    """The pass rule lives in Python (grader) and SQL (summary). They must agree."""
    learner = add_learner(db, f"TEST-{correct}")
    add_attempt(db, learner, correct=correct, minutes=0, threshold=0.8)
    (row,) = hr_summary(db)
    key = {f"q{i}": "A" for i in range(5)}
    answers = {f"q{i}": ("A" if i < correct else "B") for i in range(5)}
    assert row.passed == grade_quiz(answers, key, 0.8).passed