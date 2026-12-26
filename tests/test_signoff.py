import pytest
from sqlalchemy import select

from app.models import HrUser, SignoffEvent
from app.services.learners import LearnerNotFoundError
from app.services.progress import complete_item, module_status
from app.services.signoff import (
    OrientationIncompleteError,
    WrongStepError,
    acknowledge,
    approve,
    request_coaching,
    signoff_status,
    waiting_reviews,
)
from tests.test_progress import env, passing_attempt  # noqa: F401


@pytest.fixture
def hr(env):
    db, mods, scens = env
    user = HrUser(username="hr", password_hash="x")
    db.add(user)
    db.commit()
    return user


def finish_orientation(db, mods, scens, learner_id=1):
    for item in ("read", "vid"):
        complete_item(db, learner_id, "o-1", item, mods, scens)
    passing_attempt(db, learner_id)


def kinds(db, learner_id=1):
    return list(db.scalars(select(SignoffEvent.kind).where(SignoffEvent.learner_id == learner_id).order_by(SignoffEvent.id)))


def test_a_new_learner_is_not_ready_and_cannot_acknowledge(env):
    db, mods, scens = env
    status = signoff_status(db, 1, mods, scens)
    assert (status.state, status.can_acknowledge) == ("not_ready", False)
    with pytest.raises(OrientationIncompleteError):
        acknowledge(db, 1, mods, scens)
    assert kinds(db) == []  # nothing was recorded


def test_finishing_orientation_makes_the_learner_ready(env):
    db, mods, scens = env
    finish_orientation(db, mods, scens)
    status = signoff_status(db, 1, mods, scens)
    assert (status.state, status.can_acknowledge) == ("ready", True)


def test_acknowledging_waits_for_review_and_cannot_be_repeated(env):
    db, mods, scens = env
    finish_orientation(db, mods, scens)
    assert acknowledge(db, 1, mods, scens).state == "waiting"
    with pytest.raises(WrongStepError):
        acknowledge(db, 1, mods, scens)
    assert kinds(db) == ["acknowledged"]


def test_approval_opens_training_and_ends_the_process(env, hr):
    db, mods, scens = env
    finish_orientation(db, mods, scens)
    assert all(item.locked for item in module_status(db, 1, "t-1", mods, scens).items)
    acknowledge(db, 1, mods, scens)
    assert approve(db, 1, hr) == "approved"
    assert signoff_status(db, 1, mods, scens).state == "approved"
    assert not module_status(db, 1, "t-1", mods, scens).items[0].locked
    with pytest.raises(WrongStepError):
        approve(db, 1, hr)
    with pytest.raises(WrongStepError):
        acknowledge(db, 1, mods, scens)


def test_coaching_needs_a_fresh_acknowledgment_and_the_history_is_kept(env, hr):
    db, mods, scens = env
    finish_orientation(db, mods, scens)
    acknowledge(db, 1, mods, scens)
    assert request_coaching(db, 1, hr, "Practice handoffs") == "coaching"
    status = signoff_status(db, 1, mods, scens)
    assert (status.state, status.can_acknowledge) == ("coaching", True)
    assert all(item.locked for item in module_status(db, 1, "t-1", mods, scens).items)  # training stays closed
    acknowledge(db, 1, mods, scens)
    approve(db, 1, hr)
    assert kinds(db) == ["acknowledged", "coaching_requested", "acknowledged", "approved"]
    events = list(db.scalars(select(SignoffEvent).where(SignoffEvent.learner_id == 1).order_by(SignoffEvent.id)))
    assert [e.hr_user_id for e in events] == [None, hr.id, None, hr.id]  # who did each step


def test_a_review_needs_an_acknowledgment_first(env, hr):
    db, mods, scens = env
    with pytest.raises(WrongStepError):
        approve(db, 1, hr)
    with pytest.raises(WrongStepError):
        request_coaching(db, 1, hr, "Practice handoffs")
    with pytest.raises(LearnerNotFoundError):
        approve(db, 999, hr)
    assert kinds(db) == []


def test_waiting_reviews_lists_only_learners_whose_newest_step_is_an_acknowledgment(env, hr):
    db, mods, scens = env
    for learner_id in (1, 2):
        finish_orientation(db, mods, scens, learner_id)
        acknowledge(db, learner_id, mods, scens)
    assert [w.employee_number for w in waiting_reviews(db)] == ["E-1", "E-2"]
    approve(db, 1, hr)
    assert [w.employee_number for w in waiting_reviews(db)] == ["E-2"]
    request_coaching(db, 2, hr, "Practice handoffs")
    assert waiting_reviews(db) == []


def test_one_learners_approval_does_not_open_training_for_another(env, hr):
    db, mods, scens = env
    for learner_id in (1, 2):
        finish_orientation(db, mods, scens, learner_id)
        acknowledge(db, learner_id, mods, scens)
    approve(db, 1, hr)
    assert not module_status(db, 1, "t-1", mods, scens).items[0].locked
    assert module_status(db, 2, "t-1", mods, scens).items[0].locked
