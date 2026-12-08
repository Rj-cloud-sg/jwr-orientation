from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_learner
from app.models import Learner
from app.schemas import SummaryRowOut
from app.services.content import list_scenario_ids
from app.services.hr import hr_summary

router = APIRouter(prefix="/me")


@router.get("/results", response_model=list[SummaryRowOut])
def my_results(db: Session = Depends(get_db), learner: Learner = Depends(get_current_learner)):
    """The signed-in learner's own results, one row per scenario (never anyone else's)."""
    return [
        SummaryRowOut.model_validate(row)
        for row in hr_summary(db, list_scenario_ids(), learner_id=learner.id)
    ]
