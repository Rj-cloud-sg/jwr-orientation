from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_hr
from app.models import HrUser
from app.schemas import (
    CreateLearnerRequest,
    HrLoginRequest,
    NewAccessCodeOut,
    CoachingIn,
    OpenFlagOut,
    QuestionStatOut,
    SignoffStateOut,
    SummaryRowOut,
    TokenResponse,
    WaitingReviewOut,
)
from app.security import create_token
from app.services.content import ScenarioNotFoundError, list_scenario_ids, load_scenario
from app.services.hr import hr_summary
from app.services.hr_auth import authenticate_hr
from app.services.modules import Track, quiz_catalog, scenario_ids_in_track
from app.services.question_stats import question_stats
from app.services.safety import FlagAlreadyReviewedError, FlagNotFoundError, open_flags, review_flag
from app.services.signoff import OpenFlagsError, WrongStepError, approve, request_coaching, waiting_reviews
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
def read_summary(
    track: Track | None = None,
    db: Session = Depends(get_db),
    hr_user: HrUser = Depends(get_current_hr),
):
    if track is None:
        rows = hr_summary(db, list_scenario_ids())
    else:
        # Only the scenarios that belong to this track, in the rows and in the not-started list.
        ids = scenario_ids_in_track(track)
        rows = hr_summary(db, ids, limit_to=ids)
    return SummaryRowOut.from_rows(rows, quiz_catalog())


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


@router.get("/scenarios/{scenario_id}/question-stats", response_model=list[QuestionStatOut])
def read_question_stats(
    scenario_id: str,
    db: Session = Depends(get_db),
    hr_user: HrUser = Depends(get_current_hr),
):
    try:
        scenario = load_scenario(scenario_id)
    except ScenarioNotFoundError:
        raise HTTPException(status_code=404, detail="Scenario not found")
    return [QuestionStatOut.model_validate(stat) for stat in question_stats(db, scenario)]


@router.get("/signoffs", response_model=list[WaitingReviewOut])
def read_waiting_signoffs(db: Session = Depends(get_db), hr_user: HrUser = Depends(get_current_hr)):
    """Learners who have acknowledged orientation and are waiting for a review."""
    return [WaitingReviewOut.model_validate(row) for row in waiting_reviews(db)]


@router.post("/learners/{learner_id}/signoff/approve", response_model=SignoffStateOut)
def approve_signoff(learner_id: int, db: Session = Depends(get_db), hr_user: HrUser = Depends(get_current_hr)):
    try:
        return SignoffStateOut(state=approve(db, learner_id, hr_user))
    except LearnerNotFoundError:
        raise HTTPException(status_code=404, detail="Learner not found")
    except WrongStepError:
        raise HTTPException(status_code=409, detail="This learner is not waiting for review.")
    except OpenFlagsError:
        raise HTTPException(status_code=409, detail="Review this learner's safety flags before approving.")


@router.post("/learners/{learner_id}/signoff/coaching", response_model=SignoffStateOut)
def send_for_coaching(
    learner_id: int,
    body: CoachingIn,
    db: Session = Depends(get_db),
    hr_user: HrUser = Depends(get_current_hr),
):
    try:
        return SignoffStateOut(state=request_coaching(db, learner_id, hr_user, body.comment))
    except LearnerNotFoundError:
        raise HTTPException(status_code=404, detail="Learner not found")
    except WrongStepError:
        raise HTTPException(status_code=409, detail="This learner is not waiting for review.")


@router.get("/flags", response_model=list[OpenFlagOut])
def read_open_flags(db: Session = Depends(get_db), hr_user: HrUser = Depends(get_current_hr)):
    """Safety flags nobody has reviewed yet."""
    return open_flags(db)


@router.post("/flags/{flag_id}/review", status_code=204)
def mark_flag_reviewed(flag_id: int, db: Session = Depends(get_db), hr_user: HrUser = Depends(get_current_hr)):
    try:
        review_flag(db, flag_id, hr_user)
    except FlagNotFoundError:
        raise HTTPException(status_code=404, detail="Flag not found")
    except FlagAlreadyReviewedError:
        raise HTTPException(status_code=409, detail="This flag has already been reviewed.")
