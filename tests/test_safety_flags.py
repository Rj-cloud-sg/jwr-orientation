"""Unsafe answers raise flags, and HR must review them before approving."""
from app.services.content import answer_key, load_scenario
from tests.test_hr_api import KEY, client, hr_headers, learner_headers  # noqa: F401

FINAL_KEY = answer_key(load_scenario("final-assessment"))
UNSAFE = {**FINAL_KEY, "q1": "A"}  # q1 is the sample safety question; its right answer is B
MESSAGE = "Sample safety concern."


def submit(client, headers, scenario_id, answers):
    r = client.post("/attempts", json={"scenario_id": scenario_id, "answers": answers}, headers=headers)
    assert r.status_code == 200
    return r.json()


def flags(client, hr):
    return client.get("/hr/flags", headers=hr).json()


def test_an_unsafe_answer_raises_a_flag_even_when_the_learner_passes(client):
    h = learner_headers(client)
    submit(client, h, "scenario-1", KEY)
    assert submit(client, h, "final-assessment", UNSAFE)["passed"] is True  # 9 of 10
    (flag,) = flags(client, hr_headers(client))
    assert flag["employee_number"] == "TEST-1" and flag["description"] == MESSAGE
    assert client.get("/me/signoff", headers=h).json()["safety_flags"] == [MESSAGE]


def test_an_ordinary_wrong_answer_raises_nothing(client):
    h = learner_headers(client)
    submit(client, h, "scenario-1", KEY)
    submit(client, h, "final-assessment", {**FINAL_KEY, "q2": "A"})  # right answer is D
    assert flags(client, hr_headers(client)) == []


def test_a_perfect_retry_does_not_clear_the_flag(client):
    h = learner_headers(client)
    submit(client, h, "scenario-1", KEY)
    submit(client, h, "final-assessment", UNSAFE)
    submit(client, h, "final-assessment", FINAL_KEY)
    assert len(flags(client, hr_headers(client))) == 1


def test_approval_waits_until_every_flag_is_reviewed(client):
    h, hr = learner_headers(client), hr_headers(client)
    submit(client, h, "scenario-1", KEY)
    submit(client, h, "final-assessment", UNSAFE)
    client.post("/me/signoff/acknowledge", headers=h)

    refused = client.post("/hr/learners/1/signoff/approve", headers=hr)
    assert refused.status_code == 409 and "safety flags" in refused.json()["detail"]
    assert client.get("/me/signoff", headers=h).json()["state"] == "waiting"

    (flag,) = flags(client, hr)
    assert client.post(f"/hr/flags/{flag['id']}/review", headers=hr).status_code == 204
    assert flags(client, hr) == []
    assert client.post(f"/hr/flags/{flag['id']}/review", headers=hr).status_code == 409  # only once
    assert client.post("/hr/learners/1/signoff/approve", headers=hr).json() == {"state": "approved"}


def test_coaching_is_allowed_while_a_flag_is_open(client):
    h, hr = learner_headers(client), hr_headers(client)
    submit(client, h, "scenario-1", KEY)
    submit(client, h, "final-assessment", UNSAFE)
    client.post("/me/signoff/acknowledge", headers=h)
    r = client.post("/hr/learners/1/signoff/coaching", json={"comment": "Hazards first"}, headers=hr)
    assert r.json() == {"state": "coaching"}


def test_flags_are_for_hr_only_and_an_unknown_one_is_404(client):
    h = learner_headers(client)
    assert client.get("/hr/flags", headers=h).status_code == 401
    assert client.post("/hr/flags/1/review", headers=h).status_code == 401
    assert client.post("/hr/flags/999/review", headers=hr_headers(client)).status_code == 404


def test_the_quiz_never_tells_the_browser_which_questions_are_safety_questions(client):
    h = learner_headers(client)
    submit(client, h, "scenario-1", KEY)
    assert "critical" not in client.get("/scenarios/final-assessment/quiz", headers=h).text
