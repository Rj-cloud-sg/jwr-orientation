from app.services.content import answer_key, load_scenario, pass_threshold
from app.services.modules import list_modules
from tests.test_hr_api import client, learner_headers  # noqa: F401

FINAL = "final-assessment"


def answers_with(wrong: int) -> dict[str, str]:
    """The answer key, with the first `wrong` questions changed to a wrong option."""
    scenario = load_scenario(FINAL)
    key = answer_key(scenario)
    answers = dict(key)
    for question in scenario.quiz.questions[:wrong]:
        answers[question.id] = next(o for o in question.options if o != key[question.id])
    return answers


def test_the_final_assessment_is_ten_questions_and_needs_eight():
    scenario = load_scenario(FINAL)
    assert len(scenario.quiz.questions) == 10 and scenario.pass_correct == 8
    assert pass_threshold(scenario) == 0.8


def test_the_final_assessment_is_the_last_orientation_item():
    orientation = [m for m in list_modules() if m.track == "orientation"]
    last_item = orientation[-1].items[-1]
    assert last_item.type == "quiz" and last_item.scenario_id == FINAL


def submit(client, headers, wrong):
    r = client.post("/attempts", json={"scenario_id": FINAL, "answers": answers_with(wrong)}, headers=headers)
    assert r.status_code == 200
    return r.json()


def test_seven_of_ten_does_not_pass_and_eight_does(client):
    h = learner_headers(client)
    assert submit(client, h, wrong=3)["passed"] is False  # 7 right
    assert submit(client, h, wrong=2)["passed"] is True  # 8 right
    assert submit(client, h, wrong=0)["passed"] is True  # 10 right
