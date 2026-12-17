from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Attempt
from app.services.content import Scenario, answer_key
from app.services.snapshots import snapshot_scenario


@dataclass(frozen=True)
class QuestionStat:
    question_id: str
    prompt: str
    answered: int  # first attempts that included an answer to this question
    missed: int
    miss_rate: float | None  # None when nobody has answered it yet


def question_stats(db: Session, scenario: Scenario) -> list[QuestionStat]:
    """How often each question is missed, counting each learner's FIRST attempt.

    First attempts only: retries come after the learner has seen the review, so
    counting them would hide what people did not know going in. Attempts saved
    before answers were stored (answers is NULL) are left out.

    Each attempt is marked against the quiz version it was taken on, so a later
    edit to the answer key cannot change an earlier learner's result. Attempts
    from before versioning (no hash) use the current key.

    The answer key lives in the content files, not the database, so the
    database picks the first attempts and Python compares them with the key.
    """
    first_attempt_id = (
        select(func.min(Attempt.id))
        .where(Attempt.scenario_id == scenario.id, Attempt.answers.is_not(None))
        .group_by(Attempt.learner_id)
    )
    rows = db.execute(
        select(Attempt.answers, Attempt.content_hash).where(Attempt.id.in_(first_attempt_id))
    ).all()
    # A JSON column can hold a JSON null as well as a SQL NULL; keep real answer dicts only.
    stored = [(answers, version) for answers, version in rows if isinstance(answers, dict)]

    current_key = answer_key(scenario)
    keys: dict[str | None, dict[str, str]] = {None: current_key}
    for version in {v for _, v in stored if v}:
        saved = snapshot_scenario(db, version)
        keys[version] = answer_key(saved) if saved else current_key

    stats = []
    for question in scenario.quiz.questions:
        # One True/False per learner: did they miss it? Skip versions without this question.
        outcomes = [
            answers[question.id] != keys[version][question.id]
            for answers, version in stored
            if question.id in answers and question.id in keys[version]
        ]
        missed = sum(outcomes)
        stats.append(
            QuestionStat(
                question_id=question.id,
                prompt=question.prompt,
                answered=len(outcomes),
                missed=missed,
                miss_rate=missed / len(outcomes) if outcomes else None,
            )
        )
    # Most-missed first; questions nobody has answered go last.
    return sorted(stats, key=lambda s: (s.miss_rate is None, -(s.miss_rate or 0), s.question_id))
