import json
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal, Union

from pydantic import BaseModel, Field, ValidationError, model_validator

from app.services.content import (
    CONTENT_ROOT,
    DEFAULT_CONTENT_DIR as DEFAULT_SCENARIOS_DIR,
    MEDIA_PATH,
    SAFE_ID,
    InvalidContentError,
    list_scenario_ids,
    load_scenario,
)

DEFAULT_MODULES_DIR = CONTENT_ROOT / "modules"
Track = Literal["orientation", "training"]
TRACK_ORDER = {"orientation": 0, "training": 1}


class UnknownModuleError(Exception):
    """Raised when a module id is unsafe or has no content file."""


class Lesson(BaseModel):
    id: str
    type: Literal["lesson"]
    title: str
    body: list[str] = Field(min_length=1)  # one string per paragraph


class Video(BaseModel):
    id: str
    type: Literal["video"]
    title: str
    src: str
    transcript: str  # required: captions/transcript are an accessibility need

    @model_validator(mode="after")
    def src_must_be_under_media(self):
        if not MEDIA_PATH.match(self.src):
            raise ValueError(f"{self.id}: video src must look like /media/name.mp4")
        return self


class QuizItem(BaseModel):
    id: str
    type: Literal["quiz"]
    title: str
    scenario_id: str  # points at an existing file in content/scenarios


Item = Annotated[Union[Lesson, Video, QuizItem], Field(discriminator="type")]


class Module(BaseModel):
    id: str
    track: Track
    title: str
    order: int
    items: list[Item] = Field(min_length=1)

    @model_validator(mode="after")
    def ids_are_safe_and_unique(self):
        if not SAFE_ID.match(self.id):
            raise ValueError(f"unsafe module id '{self.id}'")
        ids = [item.id for item in self.items]
        if any(not SAFE_ID.match(i) for i in ids):
            raise ValueError("unsafe item id")
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate item ids")
        return self


def load_module(
    module_id: str,
    modules_dir: Path = DEFAULT_MODULES_DIR,
    scenarios_dir: Path = DEFAULT_SCENARIOS_DIR,
) -> Module:
    # The id becomes part of a file path, so only allow safe characters.
    if not SAFE_ID.match(module_id):
        raise UnknownModuleError(module_id)
    path = modules_dir / f"{module_id}.json"
    if not path.is_file():
        raise UnknownModuleError(module_id)
    try:
        module = Module.model_validate(json.loads(path.read_text()))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise InvalidContentError(f"{module_id}: {exc}") from exc
    if module.id != module_id:
        raise InvalidContentError(f"{module_id}: file name and id '{module.id}' differ")
    known = set(list_scenario_ids(scenarios_dir))
    for item in module.items:
        if item.type == "quiz" and item.scenario_id not in known:
            raise InvalidContentError(f"{module_id}: quiz '{item.id}' points at missing scenario '{item.scenario_id}'")
    return module


def list_modules(
    modules_dir: Path = DEFAULT_MODULES_DIR,
    scenarios_dir: Path = DEFAULT_SCENARIOS_DIR,
) -> list[Module]:
    """Every module, orientation first, then by order. A broken file fails loudly."""
    if not modules_dir.is_dir():
        return []
    stems = sorted(p.stem for p in modules_dir.glob("*.json") if SAFE_ID.match(p.stem))
    modules = [load_module(s, modules_dir, scenarios_dir) for s in stems]
    return sorted(modules, key=lambda m: (TRACK_ORDER[m.track], m.order, m.id))


def scenario_ids_in_track(
    track: Track,
    modules_dir: Path = DEFAULT_MODULES_DIR,
    scenarios_dir: Path = DEFAULT_SCENARIOS_DIR,
) -> list[str]:
    """The quiz scenarios that belong to a track, from its modules. A scenario used by modules in both tracks
    belongs to both."""
    ids = {
        item.scenario_id
        for module in list_modules(modules_dir, scenarios_dir)
        if module.track == track
        for item in module.items
        if item.type == "quiz"
    }
    return sorted(ids)


@dataclass(frozen=True)
class QuizInfo:
    title: str
    module_order: int
    position: int  # 1 for the first quiz a learner meets, 2 for the next, and so on


def quiz_catalog(
    modules_dir: Path = DEFAULT_MODULES_DIR,
    scenarios_dir: Path = DEFAULT_SCENARIOS_DIR,
) -> dict[str, QuizInfo]:
    """Every quiz with its title and place in the course. A quiz used twice keeps its first place."""
    catalog: dict[str, QuizInfo] = {}
    for module in list_modules(modules_dir, scenarios_dir):
        for item in module.items:
            if item.type == "quiz" and item.scenario_id not in catalog:
                title = load_scenario(item.scenario_id, scenarios_dir).title
                catalog[item.scenario_id] = QuizInfo(title, module.order, len(catalog) + 1)
    return catalog
