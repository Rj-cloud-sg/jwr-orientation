from datetime import datetime

from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


class LoginRequest(BaseModel):
    employee_number: str
    access_code: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SubmitRequest(BaseModel):
    scenario_id: str
    answers: dict[str, str]


class ReviewItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    question_id: str
    prompt: str
    your_answer: str
    your_answer_text: str | None
    correct_answer: str
    correct_answer_text: str
    explanation: str


class AttemptResult(BaseModel):
    attempt_id: int
    correct: int
    total: int
    missed: list[str]
    passed: bool
    perfect: bool
    review: list[ReviewItemOut]


class PictureOut(BaseModel):
    src: str
    alt: str


class ClueOut(BaseModel):
    id: str
    x: float
    y: float
    label: str
    text: str


class PublicQuestion(BaseModel):
    """A question as the browser may see it: no correct answer, no explanation, no coaching text."""

    id: str
    prompt: str
    options: dict[str, str]
    image: PictureOut | None = None
    clues: list[ClueOut] | None = None
    instant_feedback: bool = False  # True: ask /check after each choice


class CheckRequest(BaseModel):
    option: str


class CheckResult(BaseModel):
    correct: bool
    message: str


class PublicQuiz(BaseModel):
    scenario_id: str
    title: str
    questions: list[PublicQuestion]


class AttemptReview(BaseModel):
    attempt_id: int
    scenario_id: str
    correct: int
    total: int
    review: list[ReviewItemOut]


class HrLoginRequest(BaseModel):
    username: str
    password: str


class SummaryRowOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    learner_id: int
    employee_number: str
    full_name: str | None
    scenario_id: str
    attempts: int
    best_correct: int | None
    best_total: int | None
    latest_correct: int | None
    latest_total: int | None
    passed: bool
    perfect: bool
    last_attempt_at: datetime | None
    started: bool
    # From the content files. None when the quiz is no longer part of the course.
    title: str | None = None
    module_order: int | None = None

    @classmethod
    def from_rows(cls, rows, catalog) -> "list[SummaryRowOut]":
        """Add each quiz's title, and put every learner's rows in course order."""
        last = len(catalog) + 1
        ordered = sorted(
            rows,
            key=lambda r: (r.employee_number, catalog[r.scenario_id].position if r.scenario_id in catalog else last),
        )
        result = []
        for row in ordered:
            out = cls.model_validate(row)
            info = catalog.get(row.scenario_id)
            if info:
                out.title, out.module_order = info.title, info.module_order
            result.append(out)
        return result


EmployeeNumber = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=32, pattern=r"^[A-Za-z0-9-]+$")
]
FullName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]


class CreateLearnerRequest(BaseModel):
    employee_number: EmployeeNumber
    full_name: FullName


class NewAccessCodeOut(BaseModel):
    """The only response that ever contains a plain access code."""

    id: int
    employee_number: str
    full_name: str | None
    access_code: str


class QuestionStatOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    question_id: str
    prompt: str
    answered: int
    missed: int
    miss_rate: float | None


class ItemOut(BaseModel):
    """One lesson, video or quiz entry. Fields that do not apply stay None."""
    id: str
    type: str
    title: str
    body: list[str] | None = None
    src: str | None = None
    transcript: str | None = None
    scenario_id: str | None = None


class ModuleSummaryOut(BaseModel):
    id: str
    track: str
    title: str
    order: int
    item_count: int


class ModuleOut(BaseModel):
    id: str
    track: str
    title: str
    order: int
    items: list[ItemOut]


class ItemProgressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    item_id: str
    type: str
    title: str
    done: bool
    locked: bool
    draft: dict[str, str] | None = None


class ModuleProgressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    module_id: str
    track: str
    title: str
    order: int
    items_done: int
    items_total: int
    quizzes_passed: int
    quizzes_total: int
    complete: bool
    locked: bool


class ModuleProgressDetailOut(ModuleProgressOut):
    items: list[ItemProgressOut]


class TrackProgressOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    track: str
    quizzes_passed: int
    quizzes_total: int
    percent: int
    modules: list[ModuleProgressOut]


class ResumeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    module_id: str
    item_id: str


class ProgressOut(BaseModel):
    tracks: list[TrackProgressOut]
    resume: ResumeOut | None


class DraftIn(BaseModel):
    answers: dict[str, str]


class SignoffStatusOut(BaseModel):
    """Where the learner is in the orientation sign-off."""
    model_config = ConfigDict(from_attributes=True)

    state: str  # "not_ready", "ready", "waiting", "coaching" or "approved"
    can_acknowledge: bool
    comment: str | None = None  # what to practice, while in coaching
    safety_flags: list[str] = []


class SignoffStateOut(BaseModel):
    state: str


class WaitingReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    learner_id: int
    employee_number: str
    full_name: str | None
    acknowledged_at: datetime


class CoachingIn(BaseModel):
    comment: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=400)]


class OpenFlagOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    learner_id: int
    employee_number: str
    full_name: str | None
    description: str
    created_at: datetime
