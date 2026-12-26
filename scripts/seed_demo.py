"""Fill a local database with fictional people at different stages, for a demo.

Usage:
    python -m scripts.seed_demo            (stops if any learners exist)
    python -m scripts.seed_demo --reset    (deletes ALL learners and their results first)

Create an HR user first with scripts.create_hr_user. HR users are never deleted.
"""
import argparse
import sys

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import SessionLocal, engine
from app.models import Attempt, HrUser, ItemProgress, Learner, SafetyFlag, SignoffEvent
from app.services.attempts import submit_attempt
from app.services.content import answer_key, load_scenario
from app.services.learners import register_learner
from app.services.modules import list_modules
from app.services.progress import complete_item
from app.services.signoff import acknowledge, approve

# employee number, name, how many quizzes to finish (None = all), then the sign-off steps
PEOPLE = [
    ("DEMO-1", "Avery Sample", 0, ()),
    ("DEMO-2", "Blake Sample", 6, ()),
    ("DEMO-3", "Casey Sample", -1, ()),  # everything except the final assessment
    ("DEMO-4", "Drew Sample", None, ("unsafe", "acknowledge")),  # has a safety flag to review
    ("DEMO-5", "Emery Sample", None, ("acknowledge", "approve")),
]


def _answers(scenario_id: str, wrong: int) -> dict[str, str]:
    """The right answers with some made wrong, but never on a safety question: that would raise a flag."""
    scenario = load_scenario(scenario_id)
    answers = answer_key(scenario)
    ordinary = [q for q in scenario.quiz.questions if not q.critical]
    for question in ordinary[:wrong]:
        answers[question.id] = next(o for o in question.options if o != question.correct)
    return answers


def _last_quiz() -> str:
    modules = [m for m in list_modules() if m.track == "orientation"]
    return [i.scenario_id for m in modules for i in m.items if i.type == "quiz"][-1]


def _work_through(db: Session, learner_id: int, quizzes: int | None) -> None:
    items = [(m.id, item) for m in list_modules() if m.track == "orientation" for item in m.items]
    total = sum(item.type == "quiz" for _, item in items)
    target = total if quizzes is None else quizzes if quizzes >= 0 else total + quizzes
    done = 0
    for module_id, item in items:
        if done == target:
            return
        if item.type != "quiz":
            complete_item(db, learner_id, module_id, item.id)
            continue
        if done % 4 == 1:  # a failed try first, so the history looks real
            submit_attempt(db, learner_id, item.scenario_id, _answers(item.scenario_id, wrong=3))
        submit_attempt(db, learner_id, item.scenario_id, _answers(item.scenario_id, wrong=done % 2))
        done += 1


def seed(db: Session, hr_user: HrUser) -> list[tuple[str, str, str]]:
    made = []
    for number, name, quizzes, steps in PEOPLE:
        learner, code = register_learner(db, number, name)
        _work_through(db, learner.id, quizzes)
        if "unsafe" in steps:  # one more try at the final, with a safety question wrong
            final = load_scenario(_last_quiz())
            question = next(q for q in final.quiz.questions if q.critical)
            wrong = next(o for o in question.options if o != question.correct)
            submit_attempt(db, learner.id, final.id, {**answer_key(final), question.id: wrong})
        if "acknowledge" in steps:
            acknowledge(db, learner.id)
        if "approve" in steps:
            approve(db, learner.id, hr_user)
        made.append((number, name, code))
    return made


def reset(db: Session) -> None:
    for model in (SignoffEvent, SafetyFlag, ItemProgress, Attempt, Learner):
        db.execute(delete(model))
    db.commit()


def main() -> int:
    parser = argparse.ArgumentParser(description="Add fictional demo people.")
    parser.add_argument("--reset", action="store_true", help="delete all learners and results first")
    args = parser.parse_args()

    if engine.url.host not in (None, "localhost", "127.0.0.1"):
        print("Stopped: demo data only goes into a database on this computer.", file=sys.stderr)
        return 1
    with SessionLocal() as db:
        hr_user = db.scalar(select(HrUser).order_by(HrUser.id))
        if hr_user is None:
            print("Create an HR user first: python -m scripts.create_hr_user", file=sys.stderr)
            return 1
        if args.reset:
            reset(db)
        elif db.scalar(select(Learner.id).limit(1)):
            print("Stopped: there are already learners. Use --reset to delete them and start over.", file=sys.stderr)
            return 1
        print("Access codes are shown once. HR can make new ones.")
        for number, name, code in seed(db, hr_user):
            print(f"  {number}  {name:<14} {code}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
