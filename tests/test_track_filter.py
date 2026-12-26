import json
from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Attempt, Learner
from app.services.hr import hr_summary
from app.services.modules import scenario_ids_in_track
from tests.test_hr_api import KEY, client, hr_headers, learner_headers  # noqa: F401

NOW = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)


def scenario(scenario_id):
    return {"id": scenario_id, "title": "T", "quiz": {"questions": [
        {"id": "q1", "prompt": "?", "options": {"A": "a", "B": "b"}, "correct": "A", "explanation": "e"}]}}


def module(module_id, track, scenario_id):
    return {"id": module_id, "track": track, "title": module_id, "order": 1, "items": [
        {"id": "quiz", "type": "quiz", "title": "Q", "scenario_id": scenario_id}]}


@pytest.fixture
def dirs(tmp_path):
    mods, scens = tmp_path / "modules", tmp_path / "scenarios"
    mods.mkdir()
    scens.mkdir()
    for sid in ("s-1", "s-2", "s-3"):
        (scens / f"{sid}.json").write_text(json.dumps(scenario(sid)))
    (mods / "o-1.json").write_text(json.dumps(module("o-1", "orientation", "s-1")))
    (mods / "t-1.json").write_text(json.dumps(module("t-1", "training", "s-2")))
    (mods / "t-2.json").write_text(json.dumps(module("t-2", "training", "s-1")))  # s-1 is in both tracks
    return mods, scens


def test_which_scenarios_belong_to_each_track(dirs):
    mods, scens = dirs
    assert scenario_ids_in_track("orientation", mods, scens) == ["s-1"]
    assert scenario_ids_in_track("training", mods, scens) == ["s-1", "s-2"]  # s-1 belongs to both


def test_a_track_with_no_modules_has_no_scenarios(tmp_path):
    assert scenario_ids_in_track("training", tmp_path / "none", tmp_path / "none") == []


@pytest.fixture
def db():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        learner = Learner(employee_number="E-1", access_code_hash="x")
        session.add(learner)
        session.commit()
        for sid in ("s-1", "s-2"):
            session.add(Attempt(learner_id=learner.id, scenario_id=sid, correct=5, total=5,
                                pass_threshold_used=0.8, submitted_at=NOW))
        session.commit()
        yield session


def test_limit_to_counts_only_those_scenarios(db):
    assert {r.scenario_id for r in hr_summary(db)} == {"s-1", "s-2"}
    only_s2 = hr_summary(db, ["s-2"], limit_to=["s-2"])
    assert [r.scenario_id for r in only_s2] == ["s-2"]


def test_limit_to_an_empty_list_gives_no_rows(db):
    assert hr_summary(db, [], limit_to=[]) == []


def test_not_started_rows_follow_the_limit(db):
    rows = hr_summary(db, ["s-2", "s-3"], limit_to=["s-2", "s-3"])
    assert {(r.scenario_id, r.started) for r in rows} == {("s-2", True), ("s-3", False)}


# --- the endpoint ----------------------------------------------------------------------------------

def submit(client):
    r = client.post("/attempts", json={"scenario_id": "scenario-1", "answers": KEY}, headers=learner_headers(client))
    assert r.status_code == 200


def test_track_filter_needs_an_hr_token(client):
    assert client.get("/hr/summary?track=orientation").status_code == 401


def test_an_unknown_track_is_refused(client):
    assert client.get("/hr/summary?track=nope", headers=hr_headers(client)).status_code == 422


def test_orientation_shows_the_orientation_quiz_and_no_track_shows_everything(client):
    submit(client)
    h = hr_headers(client)
    everything = client.get("/hr/summary", headers=h).json()
    orientation = client.get("/hr/summary?track=orientation", headers=h).json()
    assert [r["scenario_id"] for r in orientation] == ["scenario-1", "final-assessment"]  # course order
    assert orientation == everything  # both shipped quizzes are orientation, so the two views agree


def test_rows_for_scenarios_outside_the_track_are_left_out(client, monkeypatch):
    submit(client)
    monkeypatch.setattr("app.routers.hr.scenario_ids_in_track", lambda track: ["some-other-scenario"])
    rows = client.get("/hr/summary?track=training", headers=hr_headers(client)).json()
    assert all(r["scenario_id"] == "some-other-scenario" for r in rows)  # the scenario-1 attempt does not leak in
    assert not any(r["scenario_id"] == "scenario-1" for r in rows)
