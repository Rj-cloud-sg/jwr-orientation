from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_learner
from app.models import Learner
from app.schemas import AttemptResult, AttemptReview, ReviewItemOut, SubmitRequest
from app.services.attempts import (
    AttemptNotFoundError,
    ReviewUnavailableError,
    get_attempt_review,
    submit_attempt,
)
from app.services.content import ScenarioNotFoundError, load_scenario
from app.services.grading import InvalidSubmissionError
from app.services.progress import QuizLockedError, ensure_quiz_unlocked
from app.services.review import build_review

router = APIRouter()


@router.post("/attempts", response_model=AttemptResult)
def create_attempt(
    body: SubmitRequest,
    db: Session = Depends(get_db),
    learner: Learner = Depends(get_current_learner),
):
    try:
        ensure_quiz_unlocked(db, learner.id, body.scenario_id)
        attempt, result = submit_attempt(db, learner.id, body.scenario_id, body.answers)
    except QuizLockedError:
        raise HTTPException(status_code=409, detail="Finish the lesson and video before this quiz.")
    except ScenarioNotFoundError:
        raise HTTPException(status_code=404, detail="Scenario not found")
    except InvalidSubmissionError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    # submit_attempt already proved the scenario exists and the answers match it.
    scenario = load_scenario(body.scenario_id)
    review = build_review(scenario, body.answers, result.missed)
    return AttemptResult(
        attempt_id=attempt.id,
        correct=result.correct,
        total=result.total,
        missed=list(result.missed),
        passed=result.passed,
        perfect=result.perfect,
        review=[ReviewItemOut.model_validate(item) for item in review],
    )


@router.get("/attempts/{attempt_id}/review", response_model=AttemptReview)
def read_attempt_review(
    attempt_id: int,
    db: Session = Depends(get_db),
    learner: Learner = Depends(get_current_learner),
):
    try:
        attempt, review = get_attempt_review(db, learner.id, attempt_id)
    except AttemptNotFoundError:
        raise HTTPException(status_code=404, detail="Attempt not found")
    except ReviewUnavailableError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    return AttemptReview(
        attempt_id=attempt.id,
        scenario_id=attempt.scenario_id,
        correct=attempt.correct,
        total=attempt.total,
        review=[ReviewItemOut.model_validate(item) for item in review],
    )