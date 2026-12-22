from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import HrUser, Learner, SignoffEvent
from app.services.content import DEFAULT_CONTENT_DIR as DEFAULT_SCENARIOS_DIR
from app.services.learners import LearnerNotFoundError
from app.services.modules import DEFAULT_MODULES_DIR
from app.services.progress import all_module_statuses
from app.services.signoff_state import (
    ACKNOWLEDGED,
    APPROVED,
    COACHING_REQUESTED,
    signoff_state,
)


class OrientationIncompleteError(Exception):
    """The learner has not finished every orientation chapter."""


class WrongStepError(Exception):
    """The sign-off is not at the step this action belongs to (e.g. approving with nothing to review)."""


@dataclass(frozen=True)
class SignoffStatus:
    state: str  # "not_ready", "ready", "waiting", "coaching" or "approved"
    can_acknowledge: bool


@dataclass(frozen=True)
class WaitingReview:
    learner_id: int
    employee_number: str
    full_name: str | None
    acknowledged_at: datetime


def _orientation_complete(db: Session, learner_id: int, modules_dir: Path, scenarios_dir: Path) -> bool:
    chapters = [s for s in all_module_statuses(db, learner_id, modules_dir, scenarios_dir) if s.track == "orientation"]
    return bool(chapters) and all(c.complete for c in chapters)


def signoff_status(
    db: Session,
    learner_id: int,
    modules_dir: Path = DEFAULT_MODULES_DIR,
    scenarios_dir: Path = DEFAULT_SCENARIOS_DIR,
) -> SignoffStatus:
    state = signoff_state(db, learner_id)
    if state in ("approved", "waiting"):
        return SignoffStatus(state, can_acknowledge=False)
    complete = _orientation_complete(db, learner_id, modules_dir, scenarios_dir)
    if state == "coaching":
        return SignoffStatus("coaching", can_acknowledge=complete)
    return SignoffStatus("ready" if complete else "not_ready", can_acknowledge=complete)


def _add_event(db: Session, learner_id: int, kind: str, hr_user_id: int | None = None) -> None:
    db.add(SignoffEvent(learner_id=learner_id, kind=kind, hr_user_id=hr_user_id))
    db.commit()


def acknowledge(
    db: Session,
    learner_id: int,
    modules_dir: Path = DEFAULT_MODULES_DIR,
    scenarios_dir: Path = DEFAULT_SCENARIOS_DIR,
) -> SignoffStatus:
    """The learner says they have finished orientation. Only possible once every chapter is complete,
    and not while a review is pending or after approval."""
    status = signoff_status(db, learner_id, modules_dir, scenarios_dir)
    if status.state in ("waiting", "approved"):
        raise WrongStepError(status.state)
    if not status.can_acknowledge:
        raise OrientationIncompleteError(learner_id)
    _add_event(db, learner_id, ACKNOWLEDGED)
    return signoff_status(db, learner_id, modules_dir, scenarios_dir)


def _review(db: Session, learner_id: int, hr_user: HrUser, kind: str) -> str:
    if db.get(Learner, learner_id) is None:
        raise LearnerNotFoundError(learner_id)
    if signoff_state(db, learner_id) != "waiting":
        raise WrongStepError("nothing to review")
    _add_event(db, learner_id, kind, hr_user.id)
    return signoff_state(db, learner_id)


def approve(db: Session, learner_id: int, hr_user: HrUser) -> str:
    """An HR user approves a learner who is waiting for review. Returns the new state."""
    return _review(db, learner_id, hr_user, APPROVED)


def request_coaching(db: Session, learner_id: int, hr_user: HrUser) -> str:
    """An HR user sends a waiting learner back for coaching. The learner must acknowledge again."""
    return _review(db, learner_id, hr_user, COACHING_REQUESTED)


def waiting_reviews(db: Session) -> list[WaitingReview]:
    """Learners whose newest event is an acknowledgment, oldest first."""
    newest = select(func.max(SignoffEvent.id).label("id")).group_by(SignoffEvent.learner_id).subquery()
    rows = db.execute(
        select(SignoffEvent, Learner)
        .join(newest, SignoffEvent.id == newest.c.id)
        .join(Learner, Learner.id == SignoffEvent.learner_id)
        .where(SignoffEvent.kind == ACKNOWLEDGED)
        .order_by(SignoffEvent.id)
    ).all()
    return [WaitingReview(l.id, l.employee_number, l.full_name, e.created_at) for e, l in rows]
