from pathlib import Path

from sqlalchemy.orm import Session

from app.models import Attempt
from app.services.content import DEFAULT_CONTENT_DIR, answer_key, load_scenario
from app.services.grading import GradeResult, grade_quiz

PASS_THRESHOLD = 0.8


def submit_attempt(
    db: Session,
    learner_id: int,
    scenario_id: str,
    answers: dict[str, str],
    content_dir: Path = DEFAULT_CONTENT_DIR,
) -> tuple[Attempt, GradeResult]:
    scenario = load_scenario(scenario_id, content_dir)
    # Grade first: a malformed submission raises here, before anything is written.
    result = grade_quiz(answers, answer_key(scenario), PASS_THRESHOLD)

    attempt = Attempt(
        learner_id=learner_id,
        scenario_id=scenario_id,
        correct=result.correct,
        total=result.total,
        pass_threshold_used=PASS_THRESHOLD,
    )
    db.add(attempt)
    db.commit()
    return attempt, result