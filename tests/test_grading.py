import pytest

from app.services.grading import GradeResult, InvalidSubmissionError, grade_quiz

KEY = {"q1": "B", "q2": "C", "q3": "A", "q4": "B", "q5": "A"}


def answers_with(**changes):
    """Return a copy of the answer key with some answers changed."""
    return {**KEY, **changes}


def test_all_correct_passes_and_is_perfect():
    result = grade_quiz(dict(KEY), KEY)
    assert result == GradeResult(correct=5, total=5, missed=(), passed=True, perfect=True)


def test_one_wrong_still_passes_but_is_not_perfect():
    result = grade_quiz(answers_with(q5="C"), KEY)
    assert result == GradeResult(correct=4, total=5, missed=("q5",), passed=True, perfect=False)


def test_two_wrong_does_not_pass():
    result = grade_quiz(answers_with(q4="A", q5="C"), KEY)
    assert result == GradeResult(correct=3, total=5, missed=("q4", "q5"), passed=False, perfect=False)


def test_missing_answer_raises():
    answers = dict(KEY)
    del answers["q3"]
    with pytest.raises(InvalidSubmissionError):
        grade_quiz(answers, KEY)


def test_unknown_question_id_raises():
    with pytest.raises(InvalidSubmissionError):
        grade_quiz({**KEY, "q6": "A"}, KEY)


def test_wrong_question_id_with_right_count_raises():
    answers = dict(KEY)
    del answers["q5"]
    answers["q6"] = "A"
    with pytest.raises(InvalidSubmissionError):
        grade_quiz(answers, KEY)


def test_unrecognized_option_counts_as_wrong():
    result = grade_quiz(answers_with(q1="Z"), KEY)
    assert result.missed == ("q1",)


def test_threshold_is_configurable():
    result = grade_quiz(answers_with(q5="C"), KEY, pass_threshold=1.0)
    assert result.passed is False