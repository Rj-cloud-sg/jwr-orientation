from datetime import datetime

from pydantic import BaseModel, ConfigDict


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


class PublicQuestion(BaseModel):
    """A question as the browser may see it: no correct answer, no explanation."""

    id: str
    prompt: str
    options: dict[str, str]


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

    employee_number: str
    full_name: str | None
    scenario_id: str
    attempts: int
    best_correct: int
    best_total: int
    latest_correct: int
    latest_total: int
    passed: bool
    perfect: bool
    last_attempt_at: datetime
