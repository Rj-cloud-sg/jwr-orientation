from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_learner
from app.models import Learner
from app.schemas import CheckRequest, CheckResult, PublicQuestion, PublicQuiz
from app.services.content import ScenarioNotFoundError, load_scenario
from app.services.progress import QuizLockedError, ensure_quiz_unlocked
from app.services.scene import NoInstantFeedbackError, UnknownOptionError, UnknownQuestionError, check_choice

router = APIRouter()


@router.get("/scenarios/{scenario_id}/quiz", response_model=PublicQuiz)
def get_quiz(scenario_id: str, learner: Learner = Depends(get_current_learner)):
    try:
        scenario = load_scenario(scenario_id)
    except ScenarioNotFoundError:
        raise HTTPException(status_code=404, detail="Scenario not found")
    # The router decides what the browser may see: copy only the safe fields.
    return PublicQuiz(
        scenario_id=scenario.id,
        title=scenario.title,
        questions=[
            PublicQuestion(
                id=q.id,
                prompt=q.prompt,
                options=q.options,
                image=q.image.model_dump() if q.image else None,
                spots={k: v.model_dump() for k, v in q.spots.items()} if q.spots else None,
                instant_feedback=q.coaching is not None,
            )
            for q in scenario.quiz.questions
        ],
    )


@router.post("/scenarios/{scenario_id}/questions/{question_id}/check", response_model=CheckResult)
def check_question_choice(
    scenario_id: str,
    question_id: str,
    body: CheckRequest,
    db: Session = Depends(get_db),
    learner: Learner = Depends(get_current_learner),
):
    try:
        scenario = load_scenario(scenario_id)
    except ScenarioNotFoundError:
        raise HTTPException(status_code=404, detail="Scenario not found")
    try:
        ensure_quiz_unlocked(db, learner.id, scenario_id)  # no probing answers before the quiz is open
        result = check_choice(scenario, question_id, body.option)
    except QuizLockedError:
        raise HTTPException(status_code=409, detail="Finish the lesson and video before this quiz.")
    except UnknownQuestionError:
        raise HTTPException(status_code=404, detail="Question not found")
    except NoInstantFeedbackError:
        raise HTTPException(status_code=409, detail="This question has no instant feedback.")
    except UnknownOptionError:
        raise HTTPException(status_code=422, detail="Unknown option")
    return CheckResult(correct=result.correct, message=result.message)