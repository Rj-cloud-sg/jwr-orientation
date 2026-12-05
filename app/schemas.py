from pydantic import BaseModel


class LoginRequest(BaseModel):
    employee_number: str
    access_code: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class SubmitRequest(BaseModel):
    scenario_id: str
    answers: dict[str, str]


class AttemptResult(BaseModel):
    attempt_id: int
    correct: int
    total: int
    missed: list[str]
    passed: bool
    perfect: bool