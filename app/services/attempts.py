from pathlib import Path

from sqlalchemy.orm import Session

from app.models import Attempt
from app.services.content import DEFAULT_CONTENT_DIR, answer_key, load_scenario, pass_threshold
from app.services.grading import GradeResult, InvalidSubmissionError, grade_quiz
from app.services.progress import clear_drafts
from app.services.safety import raise_flags
from app.services.review import ReviewItem, build_review
from app.services.snapshots import ensure_snapshot, snapshot_scenario


class AttemptNotFoundError(Exception):
    """No such attempt, or it belongs to a different learner."""


class ReviewUnavailableError(Exception):
    """The attempt exists but its review can't be built."""


def submit_attempt(
    db: Session,
    learner_id: int,
    scenario_id: str,
    answers: dict[str, str],
    content_dir: Path = DEFAULT_CONTENT_DIR,
) -> tuple[Attempt, GradeResult]:
    scenario = load_scenario(scenario_id, content_dir)
    # Grade first: a malformed submission raises here, before anything is written.
    threshold = pass_threshold(scenario)
    result = grade_quiz(answers, answer_key(scenario), threshold)

    # Save the exact quiz version used, in the same transaction as the attempt.
    content_hash = ensure_snapshot(db, scenario)
    attempt = Attempt(
        learner_id=learner_id,
        scenario_id=scenario_id,
        correct=result.correct,
        total=result.total,
        pass_threshold_used=threshold,
        answers=dict(answers),
        content_hash=content_hash,
    )
    db.add(attempt)
    raise_flags(db, attempt, scenario, result.missed)
    clear_drafts(db, learner_id, scenario_id)  # the saved draft is now a real attempt
    db.commit()
    return attempt, result


def get_attempt_review(
    db: Session,
    learner_id: int,
    attempt_id: int,
    content_dir: Path = DEFAULT_CONTENT_DIR,
) -> tuple[Attempt, list[ReviewItem]]:
    attempt = db.get(Attempt, attempt_id)
    # Someone else's attempt looks exactly like one that doesn't exist.
    if attempt is None or attempt.learner_id != learner_id:
        raise AttemptNotFoundError(attempt_id)
    if attempt.answers is None:
        raise ReviewUnavailableError("This attempt has no saved answers.")

    # Review against the version the learner actually saw. Attempts saved
    # before versioning have no hash and fall back to the current content.
    scenario = snapshot_scenario(db, attempt.content_hash) if attempt.content_hash else None
    if scenario is None:
        scenario = load_scenario(attempt.scenario_id, content_dir)
    try:
        result = grade_quiz(attempt.answers, answer_key(scenario), attempt.pass_threshold_used)
    except InvalidSubmissionError as exc:
        raise ReviewUnavailableError("The quiz has changed since this attempt.") from exc
    return attempt, build_review(scenario, attempt.answers, result.missed)