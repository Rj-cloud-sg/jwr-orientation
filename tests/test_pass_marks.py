import json

import pytest
from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Attempt, Learner
from app.services.attempts import submit_attempt
from app.services.content import Scenario, load_scenario, pass_threshold
from app.services.grading import grade_quiz
from app.services.hr import hr_summary


def quiz(total, **extra):
    questions = [
        {"id": f"q{i}", "prompt": "?", "options": {"A": "a", "B": "b"}, "correct": "A", "explanation": "e"}
        for i in range(total)
    ]
    return {"id": "s-1", "title": "T", "quiz": {"questions": questions}, **extra}


def test_default_pass_mark_is_eighty_percent():
    assert pass_threshold(Scenario.model_validate(quiz(5))) == 0.8


@pytest.mark.parametrize("bad", [0, -1, 6])
def test_pass_correct_must_fit_the_quiz(bad):
    with pytest.raises(ValidationError):
        Scenario.model_validate(quiz(5, pass_correct=bad))


@pytest.mark.parametrize("total,need", [(5, 4), (10, 8), (12, 10), (7, 3), (3, 3)])
def test_grader_and_sql_agree_at_every_score_for_a_custom_pass_mark(total, need):
    """4/5, 8/10 and 10/12 are the company's marks. The boundary score must pass in both places."""
    threshold = pass_threshold(Scenario.model_validate(quiz(total, pass_correct=need)))
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    key = {f"q{i}": "A" for i in range(total)}
    with Session(engine) as db:
        for correct in range(total + 1):
            learner = Learner(employee_number=f"E-{correct}", access_code_hash="x")
            db.add(learner)
            db.flush()
            db.add(Attempt(learner_id=learner.id, scenario_id="s-1", correct=correct, total=total,
                           pass_threshold_used=threshold))
        db.commit()
        by_number = {r.employee_number: r.passed for r in hr_summary(db, ["s-1"])}
    for correct in range(total + 1):
        answers = {f"q{i}": ("A" if i < correct else "B") for i in range(total)}
        python_says = grade_quiz(answers, key, threshold).passed
        assert python_says == (correct >= need)
        assert by_number[f"E-{correct}"] == python_says


def test_submit_attempt_uses_the_scenarios_own_pass_mark(tmp_path):
    (tmp_path / "s-1.json").write_text(json.dumps(quiz(12, pass_correct=10)))
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        learner = Learner(employee_number="E-1", access_code_hash="x")
        db.add(learner)
        db.commit()
        results = {}
        for right in (9, 10):
            answers = {f"q{i}": ("A" if i < right else "B") for i in range(12)}
            attempt, result = submit_attempt(db, learner.id, "s-1", answers, tmp_path)
            results[right] = (result.passed, attempt.pass_threshold_used)
    assert results[9][0] is False and results[10][0] is True
    assert results[10][1] == 10 / 12


def test_existing_placeholder_scenario_still_uses_the_default():
    assert pass_threshold(load_scenario("scenario-1")) == 0.8
