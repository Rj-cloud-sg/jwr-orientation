from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Attempt
from app.services.content import Scenario, answer_key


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

    The answer key lives in the content files, not the database, so the
    database picks the first attempts and Python compares them with the key.
    """
    first_attempt_id = (
        select(func.min(Attempt.id))
        .where(Attempt.scenario_id == scenario.id, Attempt.answers.is_not(None))
        .group_by(Attempt.learner_id)
    )
    rows = db.scalars(select(Attempt.answers).where(Attempt.id.in_(first_attempt_id))).all()
    # A JSON column can hold a JSON null as well as a SQL NULL; keep real answer dicts only.
    stored = [answers for answers in rows if isinstance(answers, dict)]

    key = answer_key(scenario)
    stats = []
    for question in scenario.quiz.questions:
        given = [answers[question.id] for answers in stored if question.id in answers]
        missed = sum(1 for letter in given if letter != key[question.id])
        stats.append(
            QuestionStat(
                question_id=question.id,
                prompt=question.prompt,
                answered=len(given),
                missed=missed,
                miss_rate=missed / len(given) if given else None,
            )
        )
    # Most-missed first; questions nobody has answered go last.
    return sorted(stats, key=lambda s: (s.miss_rate is None, -(s.miss_rate or 0), s.question_id))
