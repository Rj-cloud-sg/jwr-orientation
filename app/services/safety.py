"""Safety flags: raised when a learner gets a safety question wrong, closed when HR reviews them."""

from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Attempt, HrUser, Learner, SafetyFlag
from app.services.content import Scenario


class FlagNotFoundError(Exception):
    """No flag has this id."""


class FlagAlreadyReviewedError(Exception):
    """Someone has already reviewed this flag."""


@dataclass(frozen=True)
class OpenFlag:
    id: int
    learner_id: int
    employee_number: str
    full_name: str | None
    description: str
    created_at: datetime


def raise_flags(db: Session, attempt: Attempt, scenario: Scenario, missed: list[str]) -> None:
    """Add a flag for each safety question this attempt got wrong. The caller commits, so the attempt
    and its flags are saved together or not at all."""
    db.flush()  # gives the new attempt its id
    for question in scenario.quiz.questions:
        if question.critical and question.id in missed:
            db.add(SafetyFlag(
                learner_id=attempt.learner_id,
                attempt_id=attempt.id,
                question_id=question.id,
                description=question.critical,
            ))


def open_flags(db: Session, learner_id: int | None = None) -> list[OpenFlag]:
    """Flags nobody has reviewed yet, oldest first; for one learner or everyone."""
    query = (
        select(SafetyFlag, Learner)
        .join(Learner, Learner.id == SafetyFlag.learner_id)
        .where(SafetyFlag.reviewed_at.is_(None))
        .order_by(SafetyFlag.id)
    )
    if learner_id is not None:
        query = query.where(SafetyFlag.learner_id == learner_id)
    return [
        OpenFlag(flag.id, learner.id, learner.employee_number, learner.full_name, flag.description, flag.created_at)
        for flag, learner in db.execute(query)
    ]


def review_flag(db: Session, flag_id: int, hr_user: HrUser) -> None:
    """Record that this HR user talked the decision through with the learner."""
    flag = db.get(SafetyFlag, flag_id)
    if flag is None:
        raise FlagNotFoundError(flag_id)
    if flag.reviewed_at is not None:
        raise FlagAlreadyReviewedError(flag_id)
    flag.reviewed_by = hr_user.id
    flag.reviewed_at = datetime.now(timezone.utc)
    db.commit()
