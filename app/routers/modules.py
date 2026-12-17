from fastapi import APIRouter, Depends, HTTPException

from app.deps import get_current_learner
from app.models import Learner
from app.schemas import ItemOut, ModuleOut, ModuleSummaryOut
from app.services.modules import UnknownModuleError, list_modules, load_module

router = APIRouter()


@router.get("/modules", response_model=list[ModuleSummaryOut])
def get_modules(learner: Learner = Depends(get_current_learner)):
    return [
        ModuleSummaryOut(id=m.id, track=m.track, title=m.title, order=m.order, item_count=len(m.items))
        for m in list_modules()
    ]


@router.get("/modules/{module_id}", response_model=ModuleOut)
def get_module(module_id: str, learner: Learner = Depends(get_current_learner)):
    try:
        module = load_module(module_id)
    except UnknownModuleError:
        raise HTTPException(status_code=404, detail="Module not found")
    # Quiz items only name their scenario; answers stay in the scenario file.
    return ModuleOut(
        id=module.id,
        track=module.track,
        title=module.title,
        order=module.order,
        items=[ItemOut(**item.model_dump()) for item in module.items],
    )
