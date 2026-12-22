import json

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.db import Base
from app.models import Attempt, ItemProgress, Learner, SignoffEvent
from app.services.attempts import submit_attempt
from app.services.modules import UnknownModuleError
from app.services.progress import (
    InvalidDraftError,
    ItemLockedError,
    ItemNotFoundError,
    QuizLockedError,
    WrongItemTypeError,
    all_module_statuses,
    complete_item,
    ensure_quiz_unlocked,
    module_status,
    resume_point,
    save_draft,
    track_statuses,
)

SCENARIO = {
    "id": "s-1",
    "title": "T",
    "quiz": {"questions": [
        {"id": f"q{i}", "prompt": "?", "options": {"A": "a", "B": "b"}, "correct": "A", "explanation": "e"}
        for i in range(2)
    ]},
}


def module(module_id, track="orientation", order=1, scenario_id="s-1"):
    return {
        "id": module_id, "track": track, "title": module_id, "order": order,
        "items": [
            {"id": "read", "type": "lesson", "title": "L", "body": ["p"]},
            {"id": "vid", "type": "video", "title": "V", "src": "/media/a.mp4", "transcript": "t"},
            {"id": "quiz", "type": "quiz", "title": "Q", "scenario_id": scenario_id},
        ],
    }


@pytest.fixture
def env(tmp_path):
    mods, scens = tmp_path / "modules", tmp_path / "scenarios"
    mods.mkdir()
    scens.mkdir()
    (scens / "s-1.json").write_text(json.dumps(SCENARIO))
    (mods / "o-1.json").write_text(json.dumps(module("o-1")))
    (scens / "s-2.json").write_text(json.dumps(dict(SCENARIO, id="s-2")))
    (mods / "t-1.json").write_text(json.dumps(module("t-1", "training", scenario_id="s-2")))
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        db.add_all([Learner(employee_number="E-1", access_code_hash="x"), Learner(employee_number="E-2", access_code_hash="x")])
        db.commit()
        yield db, mods, scens


def passing_attempt(db, learner_id, correct=2, scenario_id="s-1"):
    db.add(Attempt(learner_id=learner_id, scenario_id=scenario_id, correct=correct, total=2, pass_threshold_used=0.8))
    db.commit()


def approve_signoff(db, learner_id):
    """Record an approved sign-off directly, which opens the training track."""
    db.add(SignoffEvent(learner_id=learner_id, kind="approved"))
    db.commit()


def flags(status):
    return [(i.item_id, i.done, i.locked) for i in status.items]


def test_a_new_learner_has_only_the_first_item_unlocked(env):
    db, mods, scens = env
    status = module_status(db, 1, "o-1", mods, scens)
    assert flags(status) == [("read", False, False), ("vid", False, True), ("quiz", False, True)]
    assert (status.items_done, status.items_total, status.complete) == (0, 3, False)


def test_finishing_an_item_unlocks_the_next_one(env):
    db, mods, scens = env
    status = complete_item(db, 1, "o-1", "read", mods, scens)
    assert flags(status) == [("read", True, False), ("vid", False, False), ("quiz", False, True)]


def test_items_cannot_be_finished_out_of_order(env):
    db, mods, scens = env
    with pytest.raises(ItemLockedError):
        complete_item(db, 1, "o-1", "vid", mods, scens)


def test_quizzes_are_not_marked_done_by_hand(env):
    db, mods, scens = env
    complete_item(db, 1, "o-1", "read", mods, scens)
    complete_item(db, 1, "o-1", "vid", mods, scens)
    with pytest.raises(WrongItemTypeError):
        complete_item(db, 1, "o-1", "quiz", mods, scens)


def test_finishing_twice_keeps_the_first_completion_time(env):
    db, mods, scens = env
    complete_item(db, 1, "o-1", "read", mods, scens)
    first = db.get(ItemProgress, (1, "o-1", "read")).completed_at
    complete_item(db, 1, "o-1", "read", mods, scens)
    assert db.get(ItemProgress, (1, "o-1", "read")).completed_at == first


def test_unknown_module_or_item(env):
    db, mods, scens = env
    with pytest.raises(UnknownModuleError):
        complete_item(db, 1, "nope", "read", mods, scens)
    with pytest.raises(ItemNotFoundError):
        complete_item(db, 1, "o-1", "nope", mods, scens)


def test_a_quiz_is_done_only_when_a_passing_attempt_exists(env):
    db, mods, scens = env
    complete_item(db, 1, "o-1", "read", mods, scens)
    complete_item(db, 1, "o-1", "vid", mods, scens)
    passing_attempt(db, 1, correct=1)  # 1 of 2 is below the pass mark
    assert module_status(db, 1, "o-1", mods, scens).quizzes_passed == 0
    passing_attempt(db, 1, correct=2)
    status = module_status(db, 1, "o-1", mods, scens)
    assert (status.quizzes_passed, status.items_done, status.complete) == (1, 3, True)


def test_one_learners_progress_does_not_affect_another(env):
    db, mods, scens = env
    complete_item(db, 1, "o-1", "read", mods, scens)
    assert module_status(db, 2, "o-1", mods, scens).items_done == 0


def test_track_percent_counts_passed_quizzes_only(env):
    db, mods, scens = env
    complete_item(db, 1, "o-1", "read", mods, scens)
    complete_item(db, 1, "o-1", "vid", mods, scens)
    before = {t.track: t.percent for t in track_statuses(all_module_statuses(db, 1, mods, scens))}
    assert before == {"orientation": 0, "training": 0}  # reading and watching do not move the bar
    passing_attempt(db, 1)
    after = {t.track: (t.quizzes_passed, t.quizzes_total, t.percent) for t in track_statuses(all_module_statuses(db, 1, mods, scens))}
    assert after == {"orientation": (1, 1, 100), "training": (0, 1, 0)}


def test_resume_point_is_the_first_unfinished_item(env):
    db, mods, scens = env
    assert resume_point(all_module_statuses(db, 1, mods, scens)).item_id == "read"
    complete_item(db, 1, "o-1", "read", mods, scens)
    point = resume_point(all_module_statuses(db, 1, mods, scens))
    assert (point.module_id, point.item_id) == ("o-1", "vid")


def test_resume_moves_to_the_next_module_then_to_nothing(env):
    db, mods, scens = env
    for item in ("read", "vid"):
        complete_item(db, 1, "o-1", item, mods, scens)
    passing_attempt(db, 1)
    assert resume_point(all_module_statuses(db, 1, mods, scens)) is None  # training waits for approval
    approve_signoff(db, 1)
    point = resume_point(all_module_statuses(db, 1, mods, scens))
    assert (point.module_id, point.item_id) == ("t-1", "read")
    for item in ("read", "vid"):
        complete_item(db, 1, "t-1", item, mods, scens)
    assert resume_point(all_module_statuses(db, 1, mods, scens)).item_id == "quiz"
    passing_attempt(db, 1, scenario_id="s-2")
    assert resume_point(all_module_statuses(db, 1, mods, scens)) is None


def unlock_quiz(db, mods, scens):
    complete_item(db, 1, "o-1", "read", mods, scens)
    complete_item(db, 1, "o-1", "vid", mods, scens)


def test_a_draft_is_saved_and_returned(env):
    db, mods, scens = env
    unlock_quiz(db, mods, scens)
    save_draft(db, 1, "o-1", "quiz", {"q0": "B"}, mods, scens)
    quiz_item = module_status(db, 1, "o-1", mods, scens).items[2]
    assert quiz_item.draft == {"q0": "B"}
    save_draft(db, 1, "o-1", "quiz", {"q0": "B", "q1": "A"}, mods, scens)  # saving again replaces it
    assert module_status(db, 1, "o-1", mods, scens).items[2].draft == {"q0": "B", "q1": "A"}


@pytest.mark.parametrize("answers", [{"zzz": "A"}, {"q0": "Z"}])
def test_a_draft_must_name_real_questions_and_options(env, answers):
    db, mods, scens = env
    unlock_quiz(db, mods, scens)
    with pytest.raises(InvalidDraftError):
        save_draft(db, 1, "o-1", "quiz", answers, mods, scens)


def test_drafts_only_for_unlocked_quizzes(env):
    db, mods, scens = env
    with pytest.raises(ItemLockedError):
        save_draft(db, 1, "o-1", "quiz", {"q0": "A"}, mods, scens)
    with pytest.raises(WrongItemTypeError):
        save_draft(db, 1, "o-1", "read", {"q0": "A"}, mods, scens)


def test_submitting_the_quiz_clears_the_draft_and_keeps_the_attempt(env):
    db, mods, scens = env
    unlock_quiz(db, mods, scens)
    save_draft(db, 1, "o-1", "quiz", {"q0": "A"}, mods, scens)
    submit_attempt(db, 1, "s-1", {"q0": "A", "q1": "A"}, scens)
    status = module_status(db, 1, "o-1", mods, scens)
    assert status.items[2].draft is None and status.items[2].done
    assert len(db.scalars(select(Attempt)).all()) == 1


def test_losing_a_row_creation_race_does_not_fail(env, monkeypatch):
    db, mods, scens = env
    complete_item(db, 1, "o-1", "read", mods, scens)
    real_get, calls = db.get, {"n": 0}

    def get_once_empty(model, key):
        calls["n"] += 1
        return None if (model is ItemProgress and calls["n"] == 1) else real_get(model, key)

    monkeypatch.setattr(db, "get", get_once_empty)
    status = complete_item(db, 1, "o-1", "read", mods, scens)  # the row exists but the first look misses it
    assert status.items[0].done



def test_quiz_is_locked_until_lesson_and_video_are_done(env):
    db, mods, scens = env
    with pytest.raises(QuizLockedError):
        ensure_quiz_unlocked(db, 1, "s-1", mods, scens)
    complete_item(db, 1, "o-1", "read", mods, scens)
    with pytest.raises(QuizLockedError):
        ensure_quiz_unlocked(db, 1, "s-1", mods, scens)
    complete_item(db, 1, "o-1", "vid", mods, scens)
    ensure_quiz_unlocked(db, 1, "s-1", mods, scens)  # now open: no error
    with pytest.raises(QuizLockedError):  # another learner has not done them
        ensure_quiz_unlocked(db, 2, "s-1", mods, scens)


def test_a_scenario_in_no_module_is_not_gated(env):
    db, mods, scens = env
    (scens / "loose.json").write_text(json.dumps(dict(SCENARIO, id="loose")))
    ensure_quiz_unlocked(db, 1, "loose", mods, scens)


def test_a_quiz_shared_by_two_modules_is_open_if_unlocked_in_one(env):
    db, mods, scens = env
    (mods / "t-0.json").write_text(json.dumps(module("t-0", "training", order=0, scenario_id="s-1")))
    approve_signoff(db, 1)  # training chapters stay locked until the sign-off is approved
    complete_item(db, 1, "t-0", "read", mods, scens)
    complete_item(db, 1, "t-0", "vid", mods, scens)
    ensure_quiz_unlocked(db, 1, "s-1", mods, scens)  # open through t-0, though o-1 is still locked


def test_a_chapter_is_locked_until_the_earlier_chapters_in_its_track_are_done(env):
    db, mods, scens = env
    (scens / "s-3.json").write_text(json.dumps(dict(SCENARIO, id="s-3")))
    (mods / "o-2.json").write_text(json.dumps(module("o-2", order=2, scenario_id="s-3")))

    def second(learner_id=1):
        return module_status(db, learner_id, "o-2", mods, scens)

    assert all(item.locked for item in second().items)  # even the first lesson is locked
    with pytest.raises(ItemLockedError):
        complete_item(db, 1, "o-2", "read", mods, scens)
    with pytest.raises(ItemLockedError):
        save_draft(db, 1, "o-2", "quiz", {"q0": "A"}, mods, scens)
    with pytest.raises(QuizLockedError):
        ensure_quiz_unlocked(db, 1, "s-3", mods, scens)

    complete_item(db, 1, "o-1", "read", mods, scens)
    complete_item(db, 1, "o-1", "vid", mods, scens)
    assert all(item.locked for item in second().items)  # chapter 1's quiz is not passed yet
    passing_attempt(db, 1)
    assert flags(second()) == [("read", False, False), ("vid", False, True), ("quiz", False, True)]
    assert all(item.locked for item in second(learner_id=2).items)  # another learner has not finished chapter 1


def test_training_is_locked_until_the_signoff_is_approved(env):
    db, mods, scens = env
    assert all(item.locked for item in module_status(db, 1, "t-1", mods, scens).items)
    approve_signoff(db, 1)
    assert flags(module_status(db, 1, "t-1", mods, scens))[0] == ("read", False, False)
    assert all(item.locked for item in module_status(db, 2, "t-1", mods, scens).items)  # not for another learner
