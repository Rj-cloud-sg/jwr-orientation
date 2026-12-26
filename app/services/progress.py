from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import null, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import ItemProgress
from app.services.content import DEFAULT_CONTENT_DIR as DEFAULT_SCENARIOS_DIR
from app.services.content import load_scenario
from app.services.hr import hr_summary
from app.services.modules import DEFAULT_MODULES_DIR, TRACK_ORDER, Module, list_modules, load_module
from app.services.signoff_state import signoff_state


class ItemNotFoundError(Exception):
    """The module exists but has no item with that id."""


class WrongItemTypeError(Exception):
    """E.g. trying to mark a quiz 'done' (quizzes are done by passing) or save a draft on a lesson."""


class ItemLockedError(Exception):
    """An earlier item in the module is not done yet."""


class QuizLockedError(Exception):
    """The learner has not finished the items before this quiz."""


class InvalidDraftError(ValueError):
    """The draft names a question or option that does not exist."""


@dataclass(frozen=True)
class ItemStatus:
    item_id: str
    type: str
    title: str
    done: bool
    locked: bool
    draft: dict[str, str] | None


@dataclass(frozen=True)
class ModuleStatus:
    module_id: str
    track: str
    title: str
    order: int
    items_done: int
    items_total: int
    quizzes_passed: int
    quizzes_total: int
    complete: bool
    locked: bool  # an earlier chapter, or the sign-off for training, is not finished yet
    items: tuple[ItemStatus, ...]


@dataclass(frozen=True)
class TrackStatus:
    track: str
    quizzes_passed: int
    quizzes_total: int
    percent: int
    modules: tuple[ModuleStatus, ...]


@dataclass(frozen=True)
class ResumePoint:
    module_id: str
    item_id: str


def _quiz_scenarios(modules: Sequence[Module]) -> list[str]:
    return sorted({i.scenario_id for m in modules for i in m.items if i.type == "quiz"})


def _passed_scenarios(db: Session, learner_id: int, modules: Sequence[Module]) -> set[str]:
    """Which quizzes this learner has passed. Reuses the HR summary so the pass rule lives in one place."""
    ids = _quiz_scenarios(modules)
    if not ids:
        return set()
    return {row.scenario_id for row in hr_summary(db, ids, learner_id=learner_id) if row.passed}


def _status(
    module: Module,
    passed: set[str],
    rows: dict[tuple[str, str], ItemProgress],
    module_locked: bool = False,
) -> ModuleStatus:
    """One chapter's status. `module_locked` means an earlier chapter in the track is not finished yet."""
    statuses = []
    earlier_all_done = True  # an item unlocks only when everything before it is done
    for item in module.items:
        row = rows.get((module.id, item.id))
        if item.type == "quiz":
            done = item.scenario_id in passed
        else:
            done = row is not None and row.completed_at is not None
        draft = row.draft if (item.type == "quiz" and row and isinstance(row.draft, dict)) else None
        statuses.append(ItemStatus(item.id, item.type, item.title, done, module_locked or not earlier_all_done, draft))
        earlier_all_done = earlier_all_done and done
    quizzes = [s for s in statuses if s.type == "quiz"]
    return ModuleStatus(
        module_id=module.id,
        track=module.track,
        title=module.title,
        order=module.order,
        items_done=sum(s.done for s in statuses),
        items_total=len(statuses),
        quizzes_passed=sum(s.done for s in quizzes),
        quizzes_total=len(quizzes),
        complete=all(s.done for s in statuses),
        locked=module_locked,
        items=tuple(statuses),
    )


def _rows(db: Session, learner_id: int) -> dict[tuple[str, str], ItemProgress]:
    found = db.scalars(select(ItemProgress).where(ItemProgress.learner_id == learner_id)).all()
    return {(r.module_id, r.item_id): r for r in found}


def _statuses(db: Session, learner_id: int, modules: Sequence[Module]) -> list[ModuleStatus]:
    """Every chapter's status. A chapter is locked until all earlier chapters in its track are complete.
    Training chapters are also locked until the learner's orientation sign-off is approved.

    `modules` must already be in order (list_modules does that).
    """
    passed = _passed_scenarios(db, learner_id, modules)
    rows = _rows(db, learner_id)
    training_open = signoff_state(db, learner_id) == "approved"
    statuses = []
    earlier_done: dict[str, bool] = {}  # track -> every chapter so far in that track is complete
    for module in modules:
        open_now = earlier_done.get(module.track, True)
        gate_open = module.track != "training" or training_open
        status = _status(module, passed, rows, module_locked=not (open_now and gate_open))
        statuses.append(status)
        earlier_done[module.track] = open_now and status.complete
    return statuses


def all_module_statuses(
    db: Session,
    learner_id: int,
    modules_dir: Path = DEFAULT_MODULES_DIR,
    scenarios_dir: Path = DEFAULT_SCENARIOS_DIR,
) -> list[ModuleStatus]:
    return _statuses(db, learner_id, list_modules(modules_dir, scenarios_dir))


def module_status(
    db: Session,
    learner_id: int,
    module_id: str,
    modules_dir: Path = DEFAULT_MODULES_DIR,
    scenarios_dir: Path = DEFAULT_SCENARIOS_DIR,
) -> ModuleStatus:
    load_module(module_id, modules_dir, scenarios_dir)  # raises UnknownModuleError
    return next(s for s in all_module_statuses(db, learner_id, modules_dir, scenarios_dir) if s.module_id == module_id)


def track_statuses(statuses: Sequence[ModuleStatus]) -> list[TrackStatus]:
    """Roll modules up per track. The bar counts passed quizzes; lessons and videos only unlock them."""
    tracks = []
    for track in sorted({s.track for s in statuses}, key=TRACK_ORDER.get):
        mods = [s for s in statuses if s.track == track]
        passed = sum(m.quizzes_passed for m in mods)
        total = sum(m.quizzes_total for m in mods)
        tracks.append(TrackStatus(track, passed, total, round(100 * passed / total) if total else 0, tuple(mods)))
    return tracks


def resume_point(statuses: Sequence[ModuleStatus]) -> ResumePoint | None:
    """The first item the learner has not finished, in the first module they have not completed.

    None when everything is finished, or when the next item is still locked (training before approval).
    """
    for module in statuses:
        for item in module.items:
            if not item.done:
                return None if item.locked else ResumePoint(module.module_id, item.item_id)
    return None


def _find_item(status: ModuleStatus, item_id: str) -> ItemStatus:
    for item in status.items:
        if item.item_id == item_id:
            return item
    raise ItemNotFoundError(item_id)


def _row_for_update(db: Session, learner_id: int, module_id: str, item_id: str) -> ItemProgress:
    key = (learner_id, module_id, item_id)
    row = db.get(ItemProgress, key)
    if row is None:
        try:
            # A savepoint, so a double click that loses the race only undoes its own insert.
            with db.begin_nested():
                row = ItemProgress(learner_id=learner_id, module_id=module_id, item_id=item_id)
                db.add(row)
        except IntegrityError:
            row = db.get(ItemProgress, key)
    return row


def complete_item(
    db: Session,
    learner_id: int,
    module_id: str,
    item_id: str,
    modules_dir: Path = DEFAULT_MODULES_DIR,
    scenarios_dir: Path = DEFAULT_SCENARIOS_DIR,
) -> ModuleStatus:
    """Mark a lesson or video done. Quizzes are never marked: they are done by passing."""
    status = module_status(db, learner_id, module_id, modules_dir, scenarios_dir)
    item = _find_item(status, item_id)
    if item.type == "quiz":
        raise WrongItemTypeError("Quizzes are completed by passing them.")
    if item.locked:
        raise ItemLockedError(item_id)
    row = _row_for_update(db, learner_id, module_id, item_id)
    if row.completed_at is None:  # doing it twice changes nothing
        row.completed_at = datetime.now(timezone.utc)
        db.commit()
    return module_status(db, learner_id, module_id, modules_dir, scenarios_dir)


def save_draft(
    db: Session,
    learner_id: int,
    module_id: str,
    item_id: str,
    answers: dict[str, str],
    modules_dir: Path = DEFAULT_MODULES_DIR,
    scenarios_dir: Path = DEFAULT_SCENARIOS_DIR,
) -> None:
    """Remember a learner's unsubmitted quiz answers so they can come back to them."""
    module = load_module(module_id, modules_dir, scenarios_dir)
    status = module_status(db, learner_id, module_id, modules_dir, scenarios_dir)
    item = _find_item(status, item_id)
    if item.type != "quiz":
        raise WrongItemTypeError("Only quizzes have drafts.")
    if item.locked:
        raise ItemLockedError(item_id)
    scenario_id = next(i.scenario_id for i in module.items if i.id == item_id)
    options = {q.id: q.options for q in load_scenario(scenario_id, scenarios_dir).quiz.questions}
    for question_id, option in answers.items():
        if question_id not in options or option not in options[question_id]:
            raise InvalidDraftError(f"Unknown question or option: {question_id}")
    row = _row_for_update(db, learner_id, module_id, item_id)
    row.scenario_id = scenario_id
    row.draft = dict(answers)
    db.commit()


def ensure_quiz_unlocked(
    db: Session,
    learner_id: int,
    scenario_id: str,
    modules_dir: Path = DEFAULT_MODULES_DIR,
    scenarios_dir: Path = DEFAULT_SCENARIOS_DIR,
) -> None:
    """Refuse a quiz submission if the learner has not unlocked the quiz in a module.

    A quiz is unlocked when the items before it in its chapter are done and every earlier chapter in
    the track is complete.

    A scenario that appears in no module is not gated. A scenario used by several modules is open
    if it is unlocked in at least one of them.
    """
    modules = list_modules(modules_dir, scenarios_dir)
    if not any(i.type == "quiz" and i.scenario_id == scenario_id for m in modules for i in m.items):
        return
    for module, status in zip(modules, _statuses(db, learner_id, modules)):
        for item, state in zip(module.items, status.items):
            if item.type == "quiz" and item.scenario_id == scenario_id and not state.locked:
                return
    raise QuizLockedError(scenario_id)


def clear_drafts(db: Session, learner_id: int, scenario_id: str) -> None:
    """Forget the learner's saved draft for this quiz. Called when they submit it (no commit here)."""
    db.execute(
        update(ItemProgress)
        .where(ItemProgress.learner_id == learner_id, ItemProgress.scenario_id == scenario_id)
        .values(draft=null())
    )
