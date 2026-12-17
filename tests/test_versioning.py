import json

import pytest
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Attempt, ContentSnapshot, Learner
from app.services.attempts import get_attempt_review, submit_attempt
from app.services.content import Scenario, content_hash, load_scenario
from app.services.question_stats import question_stats
from app.services.snapshots import ensure_snapshot


def quiz(correct="A", explanation="old", **extra):
    questions = [
        {"id": f"q{i}", "prompt": f"Q{i}?", "options": {"A": "a", "B": "b"}, "correct": correct, "explanation": explanation}
        for i in range(2)
    ]
    return {"id": "s-1", "title": "T", "quiz": {"questions": questions}, **extra}


def write(tmp_path, **kwargs):
    (tmp_path / "s-1.json").write_text(json.dumps(quiz(**kwargs)))


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(Learner(employee_number="E-1", access_code_hash="x"))
        session.add(Learner(employee_number="E-2", access_code_hash="x"))
        session.commit()
        yield session


def snapshots(db):
    return db.scalar(select(func.count()).select_from(ContentSnapshot))


def test_hash_is_stable_and_changes_with_any_edit():
    base = Scenario.model_validate(quiz())
    assert content_hash(base) == content_hash(Scenario.model_validate(quiz()))
    assert content_hash(base) != content_hash(Scenario.model_validate(quiz(explanation="new")))
    assert content_hash(base) != content_hash(Scenario.model_validate(quiz(correct="B")))
    assert content_hash(base) != content_hash(Scenario.model_validate(quiz(pass_correct=1)))


def test_same_content_is_saved_once_across_attempts(db, tmp_path):
    write(tmp_path)
    first, _ = submit_attempt(db, 1, "s-1", {"q0": "A", "q1": "A"}, tmp_path)
    second, _ = submit_attempt(db, 2, "s-1", {"q0": "B", "q1": "A"}, tmp_path)
    assert first.content_hash == second.content_hash
    assert snapshots(db) == 1


def test_review_shows_the_version_the_learner_took_after_content_changes(db, tmp_path):
    write(tmp_path, correct="A", explanation="old reason")
    attempt, _ = submit_attempt(db, 1, "s-1", {"q0": "B", "q1": "A"}, tmp_path)
    write(tmp_path, correct="B", explanation="new reason")  # the company edits the quiz
    _, review = get_attempt_review(db, 1, attempt.id, tmp_path)
    (item,) = review
    assert (item.correct_answer, item.explanation) == ("A", "old reason")
    newer, _ = submit_attempt(db, 1, "s-1", {"q0": "B", "q1": "B"}, tmp_path)
    assert newer.content_hash != attempt.content_hash
    assert snapshots(db) == 2


def test_attempt_saved_before_versioning_falls_back_to_current_content(db, tmp_path):
    write(tmp_path)
    old = Attempt(learner_id=1, scenario_id="s-1", correct=1, total=2, pass_threshold_used=0.8,
                  answers={"q0": "B", "q1": "A"})
    db.add(old)
    db.commit()
    _, review = get_attempt_review(db, 1, old.id, tmp_path)
    assert [i.question_id for i in review] == ["q0"]


def test_miss_rates_use_each_attempts_own_answer_key(db, tmp_path):
    write(tmp_path, correct="A")
    submit_attempt(db, 1, "s-1", {"q0": "A", "q1": "A"}, tmp_path)  # right under the old key
    write(tmp_path, correct="B")
    submit_attempt(db, 2, "s-1", {"q0": "B", "q1": "B"}, tmp_path)  # right under the new key
    stats = {s.question_id: s for s in question_stats(db, load_scenario("s-1", tmp_path))}
    assert (stats["q0"].answered, stats["q0"].missed) == (2, 0)


def test_losing_a_save_race_does_not_fail_the_submission(db, tmp_path, monkeypatch):
    write(tmp_path)
    scenario = load_scenario("s-1", tmp_path)
    ensure_snapshot(db, scenario)
    db.commit()
    # Pretend the first look found nothing, as if another request was saving it at the same moment.
    real_get = db.get
    calls = {"n": 0}

    def get_once_empty(model, key):
        calls["n"] += 1
        return None if calls["n"] == 1 else real_get(model, key)

    monkeypatch.setattr(db, "get", get_once_empty)
    assert ensure_snapshot(db, scenario) == content_hash(scenario)
    assert snapshots(db) == 1
