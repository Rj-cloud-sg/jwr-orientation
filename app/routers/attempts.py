from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_learner
from app.models import Learner
from app.schemas import AttemptResult, SubmitRequest
from app.services.attempts import submit_attempt
from app.services.content import ScenarioNotFoundError
from app.services.grading import InvalidSubmissionError

router = APIRouter()


@router.post("/attempts", response_model=AttemptResult)
def create_attempt(
    body: SubmitRequest,
    db: Session = Depends(get_db),
    learner: Learner = Depends(get_current_learner),
):
    try:
        attempt, result = submit_attempt(db, learner.id, body.scenario_id, body.answers)
    except ScenarioNotFoundError:
        raise HTTPException(status_code=404, detail="Scenario not found")
    except InvalidSubmissionError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    return AttemptResult(
        attempt_id=attempt.id,
        correct=result.correct,
        total=result.total,
        missed=list(result.missed),
        passed=result.passed,
        perfect=result.perfect,
    )