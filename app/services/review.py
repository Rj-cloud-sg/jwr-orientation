from dataclasses import dataclass

from app.services.content import Scenario


@dataclass(frozen=True)
class ReviewItem:
    question_id: str
    prompt: str
    your_answer: str
    your_answer_text: str | None
    correct_answer: str
    correct_answer_text: str
    explanation: str


def build_review(scenario: Scenario, answers: dict[str, str], missed: tuple[str, ...]) -> list[ReviewItem]:
    """One item per missed question: what was asked, what they chose, what was right, and why."""
    by_id = {q.id: q for q in scenario.quiz.questions}
    items = []
    for question_id in missed:
        q = by_id[question_id]
        given = answers[question_id]
        items.append(
            ReviewItem(
                question_id=question_id,
                prompt=q.prompt,
                your_answer=given,
                your_answer_text=q.options.get(given),  # None if the option id isn't recognised
                correct_answer=q.correct,
                correct_answer_text=q.options[q.correct],
                explanation=q.explanation,
            )
        )
    return items