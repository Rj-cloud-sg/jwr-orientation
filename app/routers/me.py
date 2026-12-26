from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db import get_db
from app.deps import get_current_learner
from app.models import Learner
from app.schemas import (
    DraftIn,
    ModuleProgressDetailOut,
    ProgressOut,
    SignoffStatusOut,
    SummaryRowOut,
)
from app.services.content import list_scenario_ids
from app.services.hr import hr_summary
from app.services.modules import UnknownModuleError, quiz_catalog
from app.services.signoff import OrientationIncompleteError, WrongStepError, acknowledge, signoff_status
from app.services.progress import (
    InvalidDraftError,
    ItemLockedError,
    ItemNotFoundError,
    WrongItemTypeError,
    all_module_statuses,
    complete_item,
    module_status,
    resume_point,
    save_draft,
    track_statuses,
)

router = APIRouter(prefix="/me")


@router.get("/results", response_model=list[SummaryRowOut])
def my_results(db: Session = Depends(get_db), learner: Learner = Depends(get_current_learner)):
    """The signed-in learner's own results, one row per scenario (never anyone else's)."""
    rows = hr_summary(db, list_scenario_ids(), learner_id=learner.id)
    return SummaryRowOut.from_rows(rows, quiz_catalog())


@router.get("/progress", response_model=ProgressOut)
def my_progress(db: Session = Depends(get_db), learner: Learner = Depends(get_current_learner)):
    """Progress per track and module, plus where to resume."""
    statuses = all_module_statuses(db, learner.id)
    return ProgressOut(tracks=track_statuses(statuses), resume=resume_point(statuses))


@router.get("/modules/{module_id}/progress", response_model=ModuleProgressDetailOut)
def my_module_progress(
    module_id: str, db: Session = Depends(get_db), learner: Learner = Depends(get_current_learner)
):
    try:
        return module_status(db, learner.id, module_id)
    except UnknownModuleError:
        raise HTTPException(status_code=404, detail="Module not found")


@router.post("/modules/{module_id}/items/{item_id}/complete", response_model=ModuleProgressDetailOut)
def complete_module_item(
    module_id: str,
    item_id: str,
    db: Session = Depends(get_db),
    learner: Learner = Depends(get_current_learner),
):
    """Mark a lesson or video as done (the learner pressed 'I've read/watched this')."""
    try:
        return complete_item(db, learner.id, module_id, item_id)
    except (UnknownModuleError, ItemNotFoundError):
        raise HTTPException(status_code=404, detail="Item not found")
    except (WrongItemTypeError, ItemLockedError) as exc:
        raise HTTPException(status_code=409, detail=str(exc) or "Finish the earlier items first")


@router.put("/modules/{module_id}/items/{item_id}/draft", status_code=204)
def save_quiz_draft(
    module_id: str,
    item_id: str,
    body: DraftIn,
    db: Session = Depends(get_db),
    learner: Learner = Depends(get_current_learner),
):
    """Save unsubmitted quiz answers so the learner can leave and come back."""
    try:
        save_draft(db, learner.id, module_id, item_id, body.answers)
    except (UnknownModuleError, ItemNotFoundError):
        raise HTTPException(status_code=404, detail="Item not found")
    except (WrongItemTypeError, ItemLockedError) as exc:
        raise HTTPException(status_code=409, detail=str(exc) or "Finish the earlier items first")
    except InvalidDraftError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


@router.get("/signoff", response_model=SignoffStatusOut)
def my_signoff(db: Session = Depends(get_db), learner: Learner = Depends(get_current_learner)):
    """Where the learner is in the orientation sign-off."""
    return signoff_status(db, learner.id)


@router.post("/signoff/acknowledge", response_model=SignoffStatusOut)
def acknowledge_orientation(db: Session = Depends(get_db), learner: Learner = Depends(get_current_learner)):
    """The learner says they have finished orientation. The server checks that they really have."""
    try:
        return acknowledge(db, learner.id)
    except OrientationIncompleteError:
        raise HTTPException(status_code=409, detail="Finish every orientation chapter before you acknowledge it.")
    except WrongStepError:
        raise HTTPException(status_code=409, detail="There is nothing to acknowledge right now.")
