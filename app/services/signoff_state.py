"""Where a learner is in the orientation sign-off, worked out from the events table.

Kept apart from the rules in signoff.py so that progress.py can ask "is training approved?"
without importing the code that itself needs progress.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SignoffEvent

ACKNOWLEDGED = "acknowledged"
APPROVED = "approved"
COACHING_REQUESTED = "coaching_requested"

# The newest event decides the state.
STATE_AFTER = {ACKNOWLEDGED: "waiting", APPROVED: "approved", COACHING_REQUESTED: "coaching"}


def latest_kind(db: Session, learner_id: int) -> str | None:
    return db.scalar(
        select(SignoffEvent.kind)
        .where(SignoffEvent.learner_id == learner_id)
        .order_by(SignoffEvent.id.desc())
        .limit(1)
    )


def signoff_state(db: Session, learner_id: int) -> str:
    """"none" (no events yet), "waiting" (acknowledged, not reviewed), "approved", or "coaching"
    (sent back: the learner must acknowledge again)."""
    kind = latest_kind(db, learner_id)
    return "none" if kind is None else STATE_AFTER[kind]
