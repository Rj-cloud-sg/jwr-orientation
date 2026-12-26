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
from app.services.safety import open_flags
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


class OpenFlagsError(Exception):
    """The learner has safety flags that nobody has reviewed yet."""


@dataclass(frozen=True)
class SignoffStatus:
    state: str  # "not_ready", "ready", "waiting", "coaching" or "approved"
    can_acknowledge: bool
    comment: str | None = None  # what to practice, while the learner is in coaching
    safety_flags: tuple[str, ...] = ()  # decisions a supervisor still has to talk through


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
    flags = tuple(flag.description for flag in open_flags(db, learner_id))
    if state in ("approved", "waiting"):
        return SignoffStatus(state, can_acknowledge=False, safety_flags=flags)
    complete = _orientation_complete(db, learner_id, modules_dir, scenarios_dir)
    if state == "coaching":
        return SignoffStatus("coaching", complete, _latest_comment(db, learner_id), flags)
    return SignoffStatus("ready" if complete else "not_ready", can_acknowledge=complete, safety_flags=flags)


def _latest_comment(db: Session, learner_id: int) -> str | None:
    return db.scalar(
        select(SignoffEvent.comment)
        .where(SignoffEvent.learner_id == learner_id)
        .order_by(SignoffEvent.id.desc())
        .limit(1)
    )


def _add_event(
    db: Session, learner_id: int, kind: str, hr_user_id: int | None = None, comment: str | None = None
) -> None:
    db.add(SignoffEvent(learner_id=learner_id, kind=kind, hr_user_id=hr_user_id, comment=comment))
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


def _review(db: Session, learner_id: int, hr_user: HrUser, kind: str, comment: str | None = None) -> str:
    if db.get(Learner, learner_id) is None:
        raise LearnerNotFoundError(learner_id)
    if signoff_state(db, learner_id) != "waiting":
        raise WrongStepError("nothing to review")
    if kind == APPROVED and open_flags(db, learner_id):
        raise OpenFlagsError(learner_id)
    _add_event(db, learner_id, kind, hr_user.id, comment)
    return signoff_state(db, learner_id)


def approve(db: Session, learner_id: int, hr_user: HrUser) -> str:
    """An HR user approves a learner who is waiting for review and has no open safety flags.
    Returns the new state."""
    return _review(db, learner_id, hr_user, APPROVED)


def request_coaching(db: Session, learner_id: int, hr_user: HrUser, comment: str) -> str:
    """An HR user sends a waiting learner back for coaching and says what to practice.
    The learner must acknowledge again."""
    return _review(db, learner_id, hr_user, COACHING_REQUESTED, comment)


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
