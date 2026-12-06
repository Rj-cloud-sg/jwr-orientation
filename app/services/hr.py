from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Float, case, cast, func, select
from sqlalchemy.orm import Session

from app.models import Attempt, Learner


@dataclass(frozen=True)
class SummaryRow:
    employee_number: str
    full_name: str | None
    scenario_id: str
    attempts: int
    best_correct: int
    best_total: int
    latest_correct: int
    latest_total: int
    passed: bool
    perfect: bool
    last_attempt_at: datetime


def hr_summary(db: Session) -> list[SummaryRow]:
    """One row per learner and scenario, worked out by the database from the attempt rows.

    - best and latest: which attempt is best or latest, picked with row_number()
    - passed: true if ANY attempt met the threshold that was in force when it was
      taken (so an old pass stays a pass if the pass mark is later raised)
    - perfect: true if ANY attempt scored full marks
    """
    # Cast to a decimal first: in SQL, 4 / 5 on two integers can come out as 0.
    ratio = cast(Attempt.correct, Float) / Attempt.total
    partition = [Attempt.learner_id, Attempt.scenario_id]

    # Step 1: number every attempt twice: by recency and by score.
    ranked = select(
        Attempt.learner_id,
        Attempt.scenario_id,
        Attempt.correct,
        Attempt.total,
        Attempt.submitted_at,
        (ratio >= Attempt.pass_threshold_used).label("met_threshold"),
        func.row_number()
        .over(partition_by=partition, order_by=[Attempt.submitted_at.desc(), Attempt.id.desc()])
        .label("recency_rank"),
        func.row_number()
        .over(partition_by=partition, order_by=[ratio.desc(), Attempt.id.desc()])
        .label("score_rank"),
    ).cte("ranked")

    # Step 2: collapse to one row per learner and scenario.
    summary = (
        select(
            Learner.employee_number,
            Learner.full_name,
            ranked.c.scenario_id,
            func.count().label("attempts"),
            func.max(case((ranked.c.score_rank == 1, ranked.c.correct))).label("best_correct"),
            func.max(case((ranked.c.score_rank == 1, ranked.c.total))).label("best_total"),
            func.max(case((ranked.c.recency_rank == 1, ranked.c.correct))).label("latest_correct"),
            func.max(case((ranked.c.recency_rank == 1, ranked.c.total))).label("latest_total"),
            func.max(case((ranked.c.met_threshold, 1), else_=0)).label("passed"),
            func.max(case((ranked.c.correct == ranked.c.total, 1), else_=0)).label("perfect"),
            func.max(ranked.c.submitted_at).label("last_attempt_at"),
        )
        .join(Learner, Learner.id == ranked.c.learner_id)
        .group_by(Learner.employee_number, Learner.full_name, ranked.c.scenario_id)
        .order_by(Learner.employee_number, ranked.c.scenario_id)
    )

    return [
        SummaryRow(
            employee_number=row.employee_number,
            full_name=row.full_name,
            scenario_id=row.scenario_id,
            attempts=row.attempts,
            best_correct=row.best_correct,
            best_total=row.best_total,
            latest_correct=row.latest_correct,
            latest_total=row.latest_total,
            passed=bool(row.passed),
            perfect=bool(row.perfect),
            last_attempt_at=row.last_attempt_at,
        )
        for row in db.execute(summary)
    ]