from dataclasses import dataclass


class InvalidSubmissionError(ValueError):
    """Raised when submitted answers don't match the quiz's questions."""


@dataclass(frozen=True)
class GradeResult:
    correct: int
    total: int
    missed: tuple[str, ...]
    passed: bool
    perfect: bool


def grade_quiz(answers, answer_key, pass_threshold=0.8) -> GradeResult:
    # Phase 1: validate. The submission must cover exactly the quiz's questions.
    missing = sorted(set(answer_key) - set(answers))
    unknown = sorted(set(answers) - set(answer_key))
    if missing or unknown:
        raise InvalidSubmissionError(
            f"Submission does not match the quiz. Missing: {missing}. Unknown: {unknown}."
        )

    # Phase 2: score. Walk the key so `missed` always comes out in the same order.
    missed = tuple(q for q, right in answer_key.items() if answers[q] != right)
    total = len(answer_key)
    correct = total - len(missed)

    return GradeResult(
        correct=correct,
        total=total,
        missed=missed,
        passed=correct / total >= pass_threshold,
        perfect=correct == total,
    )