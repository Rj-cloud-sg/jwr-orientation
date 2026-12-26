import hashlib
import json
import os
import re
from pathlib import Path

from pydantic import BaseModel, Field, ValidationError, model_validator

# Where the content files live. Tests set CONTENT_DIR to a small sample set, so changing the real
# lessons and quizzes never breaks them.
CONTENT_ROOT = Path(os.environ.get("CONTENT_DIR") or Path(__file__).resolve().parents[2] / "content")
DEFAULT_CONTENT_DIR = CONTENT_ROOT / "scenarios"
SAFE_ID = re.compile(r"^[a-z0-9-]+$")
DEFAULT_PASS_THRESHOLD = 0.8
# Pictures and videos are served by the app itself, so their path must stay under /media/.
MEDIA_PATH = re.compile(r"^/media/[a-z0-9][a-z0-9._-]*$")


class ScenarioNotFoundError(Exception):
    """Raised when a scenario id is unsafe or has no content file."""


class InvalidContentError(Exception):
    """Raised when a content file exists but is malformed."""


class Picture(BaseModel):
    src: str
    alt: str  # required: says what the scene shows, for someone who cannot see it

    @model_validator(mode="after")
    def src_must_be_under_media(self):
        if not MEDIA_PATH.match(self.src):
            raise ValueError("picture src must look like /media/name.webp")
        if not self.alt.strip():
            raise ValueError("picture alt text must not be empty")
        return self


class Clue(BaseModel):
    """A hotspot on the picture: something the learner can look at to understand what is going on."""

    id: str
    x: float = Field(ge=0, le=100)  # percent from the left edge
    y: float = Field(ge=0, le=100)  # percent from the top edge
    label: str
    text: str

    @model_validator(mode="after")
    def id_safe_and_words_present(self):
        if not SAFE_ID.match(self.id):
            raise ValueError(f"unsafe clue id '{self.id}'")
        if not self.label.strip() or not self.text.strip():
            raise ValueError(f"clue {self.id}: label and text must not be empty")
        return self


class Question(BaseModel):
    id: str
    prompt: str
    options: dict[str, str]
    correct: str
    explanation: str
    # Set on a question where a wrong answer is a safety concern. Says what was missed; HR reads it.
    critical: str | None = None
    # Optional "scene" fields. A plain quiz question leaves them out.
    image: Picture | None = None
    clues: list[Clue] | None = None  # things to look at in the picture
    coaching: dict[str, str] | None = None  # option id -> what to say when it is chosen wrongly

    @model_validator(mode="after")
    def correct_must_be_an_option(self):
        if self.correct not in self.options:
            raise ValueError(f"{self.id}: correct answer '{self.correct}' is not an option")
        return self

    @model_validator(mode="after")
    def scene_fields_must_fit_the_options(self):
        if self.clues is not None:
            if self.image is None:
                raise ValueError(f"{self.id}: clues need an image")
            ids = [c.id for c in self.clues]
            if len(ids) != len(set(ids)):
                raise ValueError(f"{self.id}: duplicate clue ids")
        if self.coaching is not None:
            unknown = set(self.coaching) - set(self.options)
            if unknown:
                raise ValueError(f"{self.id}: coaching names options that do not exist: {sorted(unknown)}")
            wrong = set(self.options) - {self.correct}
            missing = wrong - set(self.coaching)
            if missing:
                raise ValueError(f"{self.id}: every wrong option needs coaching, missing {sorted(missing)}")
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
    # Optional "need this many right to pass", e.g. 4 of 5 or 10 of 12.
    pass_correct: int | None = None

    @model_validator(mode="after")
    def pass_correct_must_fit_the_quiz(self):
        total = len(self.quiz.questions)
        if self.pass_correct is not None and not 1 <= self.pass_correct <= total:
            raise ValueError(f"pass_correct must be between 1 and {total}")
        return self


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


def pass_threshold(scenario: Scenario) -> float:
    """The fraction of questions that must be right. Stored on every attempt."""
    if scenario.pass_correct is None:
        return DEFAULT_PASS_THRESHOLD
    return scenario.pass_correct / len(scenario.quiz.questions)


def content_hash(scenario: Scenario) -> str:
    """A fingerprint of everything a learner could see or be graded on.

    Keys are sorted and empty optional fields left out, so adding a new
    optional field to the code does not change the hash of unchanged content.
    """
    canonical = json.dumps(scenario.model_dump(exclude_none=True), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


def answer_key(scenario: Scenario) -> dict[str, str]:
    """The {question id: correct option} dict that grade_quiz expects."""
    return {q.id: q.correct for q in scenario.quiz.questions}

def list_scenario_ids(content_dir: Path = DEFAULT_CONTENT_DIR) -> list[str]:
    """Ids of every scenario file with a safe name, sorted."""
    return sorted(p.stem for p in content_dir.glob("*.json") if SAFE_ID.match(p.stem))
