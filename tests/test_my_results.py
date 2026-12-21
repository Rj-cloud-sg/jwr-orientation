from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Attempt, Learner
from app.services.hr import hr_summary
from tests.test_hr_api import KEY, client, hr_headers, learner_headers  # noqa: F401


def test_learner_filter_returns_only_that_learners_rows():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        mine = Learner(employee_number="E-1", access_code_hash="x")
        other = Learner(employee_number="E-2", access_code_hash="x")
        db.add_all([mine, other])
        db.commit()
        for learner in (mine, other):
            db.add(Attempt(learner_id=learner.id, scenario_id="scenario-1", correct=5, total=5,
                           pass_threshold_used=0.8, submitted_at=datetime(2026, 12, 1, tzinfo=timezone.utc)))
        db.commit()
        rows = hr_summary(db, ["scenario-1", "scenario-2"], learner_id=mine.id)
        assert {r.employee_number for r in rows} == {"E-1"}
        assert [(r.scenario_id, r.started) for r in rows] == [("scenario-1", True), ("scenario-2", False)]


def test_my_results_before_any_attempt_shows_not_started(client):
    r = client.get("/me/results", headers=learner_headers(client))
    assert r.status_code == 200
    assert {row["scenario_id"] for row in r.json()} == {"scenario-1", "final-assessment"}
    assert all(row["started"] is False and row["attempts"] == 0 for row in r.json())


def test_my_results_after_attempts_shows_best_latest_and_badge(client):
    headers = learner_headers(client)
    for answers in (KEY, dict(KEY, q5="C")):
        client.post("/attempts", json={"scenario_id": "scenario-1", "answers": answers}, headers=headers)
    row = next(r for r in client.get("/me/results", headers=headers).json() if r["scenario_id"] == "scenario-1")
    assert (row["best_correct"], row["latest_correct"], row["attempts"]) == (5, 4, 2)
    assert row["passed"] is True and row["perfect"] is True


def test_my_results_needs_a_learner_token(client):
    assert client.get("/me/results").status_code == 401
    assert client.get("/me/results", headers=hr_headers(client)).status_code == 401
