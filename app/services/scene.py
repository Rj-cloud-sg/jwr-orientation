from dataclasses import dataclass

from app.services.content import Scenario


class UnknownQuestionError(Exception):
    """The scenario has no question with that id."""


class NoInstantFeedbackError(Exception):
    """The question is a plain quiz question: it has no coaching to give."""


class UnknownOptionError(ValueError):
    """The question has no option with that id."""


@dataclass(frozen=True)
class ChoiceCheck:
    correct: bool
    message: str


def check_choice(scenario: Scenario, question_id: str, option: str) -> ChoiceCheck:
    """Tell a learner whether one choice is right, with the coaching for it.

    Only questions that carry coaching answer this. The answer key still never goes
    to the browser as a whole: the learner learns one choice at a time.
    """
    question = next((q for q in scenario.quiz.questions if q.id == question_id), None)
    if question is None:
        raise UnknownQuestionError(question_id)
    if question.coaching is None:
        raise NoInstantFeedbackError(question_id)
    if option not in question.options:
        raise UnknownOptionError(option)
    if option == question.correct:
        return ChoiceCheck(True, question.explanation)
    return ChoiceCheck(False, question.coaching[option])
