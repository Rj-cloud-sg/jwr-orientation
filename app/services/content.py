import json
import re
from pathlib import Path

from pydantic import BaseModel, ValidationError, model_validator

DEFAULT_CONTENT_DIR = Path(__file__).resolve().parents[2] / "content" / "scenarios"
SAFE_ID = re.compile(r"^[a-z0-9-]+$")


class ScenarioNotFoundError(Exception):
    """Raised when a scenario id is unsafe or has no content file."""


class InvalidContentError(Exception):
    """Raised when a content file exists but is malformed."""


class Question(BaseModel):
    id: str
    prompt: str
    options: dict[str, str]
    correct: str
    explanation: str

    @model_validator(mode="after")
    def correct_must_be_an_option(self):
        if self.correct not in self.options:
            raise ValueError(f"{self.id}: correct answer '{self.correct}' is not an option")
        return self


class Quiz(BaseModel):
    questions: list[Question]

    @model_validator(mode="after")
    def ids_unique_and_not_empty(self):
        ids = [q.id for q in self.questions]
        if not ids:
            raise ValueError("quiz has no questions")
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate question ids")
        return self


class Scenario(BaseModel):
    id: str
    title: str
    quiz: Quiz


def load_scenario(scenario_id: str, content_dir: Path = DEFAULT_CONTENT_DIR) -> Scenario:
    # The id becomes part of a file path, so only allow safe characters.
    if not SAFE_ID.match(scenario_id):
        raise ScenarioNotFoundError(scenario_id)
    path = content_dir / f"{scenario_id}.json"
    if not path.is_file():
        raise ScenarioNotFoundError(scenario_id)
    try:
        return Scenario.model_validate(json.loads(path.read_text()))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise InvalidContentError(f"{scenario_id}: {exc}") from exc


def answer_key(scenario: Scenario) -> dict[str, str]:
    """The {question id: correct option} dict that grade_quiz expects."""
    return {q.id: q.correct for q in scenario.quiz.questions}

def list_scenario_ids(content_dir: Path = DEFAULT_CONTENT_DIR) -> list[str]:
    """Ids of every scenario file with a safe name, sorted."""
    return sorted(p.stem for p in content_dir.glob("*.json") if SAFE_ID.match(p.stem))
