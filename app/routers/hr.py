from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_hr
from app.models import HrUser
from app.schemas import (
    CreateLearnerRequest,
    HrLoginRequest,
    NewAccessCodeOut,
    SummaryRowOut,
    TokenResponse,
)
from app.security import create_token
from app.services.hr import hr_summary
from app.services.hr_auth import authenticate_hr
from app.services.learners import (
    LearnerExistsError,
    LearnerNotFoundError,
    register_learner,
    reset_access_code,
)

router = APIRouter(prefix="/hr")


@router.post("/login", response_model=TokenResponse)
def hr_login(body: HrLoginRequest, db: Session = Depends(get_db)):
    user = authenticate_hr(db, body.username, body.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid username or password")
    return TokenResponse(access_token=create_token(user.id, role="hr"))


@router.get("/summary", response_model=list[SummaryRowOut])
def read_summary(db: Session = Depends(get_db), hr_user: HrUser = Depends(get_current_hr)):
    return [SummaryRowOut.model_validate(row) for row in hr_summary(db)]


def _with_code(learner, code: str, response: Response) -> NewAccessCodeOut:
    response.headers["Cache-Control"] = "no-store"  # the body holds a secret
    return NewAccessCodeOut(
        id=learner.id,
        employee_number=learner.employee_number,
        full_name=learner.full_name,
        access_code=code,
    )


@router.post("/learners", response_model=NewAccessCodeOut, status_code=201)
def add_learner(
    body: CreateLearnerRequest,
    response: Response,
    db: Session = Depends(get_db),
    hr_user: HrUser = Depends(get_current_hr),
):
    try:
        learner, code = register_learner(db, body.employee_number, body.full_name)
    except LearnerExistsError:
        raise HTTPException(status_code=409, detail="That employee number already exists")
    return _with_code(learner, code, response)


@router.post("/learners/{learner_id}/reset-code", response_model=NewAccessCodeOut)
def reset_code(
    learner_id: int,
    response: Response,
    db: Session = Depends(get_db),
    hr_user: HrUser = Depends(get_current_hr),
):
    try:
        learner, code = reset_access_code(db, learner_id)
    except LearnerNotFoundError:
        raise HTTPException(status_code=404, detail="Learner not found")
    return _with_code(learner, code, response)
