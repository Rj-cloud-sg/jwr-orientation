from app.services.content import load_scenario
from app.services.review import build_review

SCENARIO = load_scenario("scenario-1")


def test_review_has_one_item_per_missed_question():
    answers = {"q1": "B", "q2": "C", "q3": "A", "q4": "B", "q5": "C"}
    review = build_review(SCENARIO, answers, ("q5",))
    assert len(review) == 1
    item = review[0]
    assert (item.question_id, item.your_answer, item.correct_answer) == ("q5", "C", "A")
    assert item.your_answer_text == "Option C"
    assert item.correct_answer_text == "Option A"


def test_perfect_attempt_has_empty_review():
    assert build_review(SCENARIO, {}, ()) == []


def test_unrecognised_option_has_no_text():
    answers = {"q5": "Z"}
    item = build_review(SCENARIO, answers, ("q5",))[0]
    assert item.your_answer == "Z"
    assert item.your_answer_text is None