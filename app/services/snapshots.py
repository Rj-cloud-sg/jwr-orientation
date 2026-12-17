from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import ContentSnapshot
from app.services.content import Scenario, content_hash


def ensure_snapshot(db: Session, scenario: Scenario) -> str:
    """Make sure this exact version of the scenario is saved; return its hash."""
    key = content_hash(scenario)
    if db.get(ContentSnapshot, key) is None:
        try:
            # A savepoint, so losing a race with another request only undoes this insert.
            with db.begin_nested():
                db.add(
                    ContentSnapshot(
                        content_hash=key,
                        scenario_id=scenario.id,
                        content=scenario.model_dump(exclude_none=True),
                    )
                )
        except IntegrityError:
            pass  # someone saved the same version a moment ago, which is fine
    return key


def snapshot_scenario(db: Session, key: str) -> Scenario | None:
    snapshot = db.get(ContentSnapshot, key)
    return Scenario.model_validate(snapshot.content) if snapshot else None
