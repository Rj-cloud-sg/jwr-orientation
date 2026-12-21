from collections.abc import Collection, Sequence
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import Float, case, cast, exists, func, literal, select, true, union_all
from sqlalchemy.orm import Session

from app.models import Attempt, Learner


@dataclass(frozen=True)
class SummaryRow:
    learner_id: int
    employee_number: str
    full_name: str | None
    scenario_id: str
    attempts: int
    best_correct: int | None
    best_total: int | None
    latest_correct: int | None
    latest_total: int | None
    passed: bool
    perfect: bool
    last_attempt_at: datetime | None
    started: bool = True


def hr_summary(
    db: Session,
    scenario_ids: Sequence[str] = (),
    learner_id: int | None = None,
    limit_to: Collection[str] | None = None,
) -> list[SummaryRow]:
    """One row per learner and scenario, worked out by the database from the attempt rows.

    - best and latest: which attempt is best or latest, picked with row_number()
    - passed: true if ANY attempt met the threshold that was in force when it was
      taken (so an old pass stays a pass if the pass mark is later raised)
    - perfect: true if ANY attempt scored full marks

    Also lists a "not started" row for every learner and each id in
    `scenario_ids` that they have no attempt for, so HR can see who still
    has to take it.

    Pass `learner_id` to get only that learner's rows (used for a learner's own results).
    Pass `limit_to` to count only attempts at those scenarios (used for the track filter).
    """
    # Cast to a decimal first: in SQL, 4 / 5 on two integers can come out as 0.
    ratio = cast(Attempt.correct, Float) / Attempt.total
    partition = [Attempt.learner_id, Attempt.scenario_id]

    # Step 1: number every attempt twice: by recency and by score.
    ranked_query = select(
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
    )
    if learner_id is not None:
        ranked_query = ranked_query.where(Attempt.learner_id == learner_id)
    if limit_to is not None:
        ranked_query = ranked_query.where(Attempt.scenario_id.in_(limit_to))
    ranked = ranked_query.cte("ranked")

    # Step 2: collapse to one row per learner and scenario.
    summary = (
        select(
            Learner.id.label("learner_id"),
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
        .group_by(Learner.id, Learner.employee_number, Learner.full_name, ranked.c.scenario_id)
        .order_by(Learner.employee_number, ranked.c.scenario_id)
    )

    rows = [
        SummaryRow(
            learner_id=row.learner_id,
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
    rows.extend(_not_started_rows(db, scenario_ids, learner_id))
    return sorted(rows, key=lambda r: (r.employee_number, r.scenario_id))


def _not_started_rows(
    db: Session, scenario_ids: Sequence[str], learner_id: int | None = None
) -> list[SummaryRow]:
    """Every (learner, scenario) pair with no attempt at all."""
    if not scenario_ids:
        return []
    # A small table of the scenario ids, built from literals so it works the
    # same on PostgreSQL and SQLite.
    scenarios = union_all(
        *[select(literal(scenario_id).label("scenario_id")) for scenario_id in scenario_ids]
    ).subquery("scenarios")
    has_attempt = exists().where(
        Attempt.learner_id == Learner.id, Attempt.scenario_id == scenarios.c.scenario_id
    )
    query = (
        select(Learner.id.label("learner_id"), Learner.employee_number, Learner.full_name, scenarios.c.scenario_id)
        .select_from(Learner)
        .join(scenarios, true())  # every learner paired with every scenario
        .where(~has_attempt)
    )
    if learner_id is not None:
        query = query.where(Learner.id == learner_id)
    return [
        SummaryRow(
            learner_id=row.learner_id,
            employee_number=row.employee_number,
            full_name=row.full_name,
            scenario_id=row.scenario_id,
            attempts=0,
            best_correct=None,
            best_total=None,
            latest_correct=None,
            latest_total=None,
            passed=False,
            perfect=False,
            last_attempt_at=None,
            started=False,
        )
        for row in db.execute(query)
    ]
