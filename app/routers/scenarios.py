from fastapi import APIRouter, Depends, HTTPException

from app.deps import get_current_learner
from app.models import Learner
from app.schemas import PublicQuestion, PublicQuiz
from app.services.content import ScenarioNotFoundError, load_scenario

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
            PublicQuestion(id=q.id, prompt=q.prompt, options=q.options)
            for q in scenario.quiz.questions
        ],
    )