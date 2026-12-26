from app.services.content import answer_key, load_scenario
from tests.test_hr_api import KEY, client, hr_headers, learner_headers  # noqa: F401

COACHING = {"comment": "Practice handoffs"}


def finish_orientation(client, headers):
    """Pass chapter 1, then the final assessment (learner_headers already did the lesson and video)."""
    for scenario_id, answers in (("scenario-1", KEY), ("final-assessment", answer_key(load_scenario("final-assessment")))):
        r = client.post("/attempts", json={"scenario_id": scenario_id, "answers": answers}, headers=headers)
        assert r.status_code == 200 and r.json()["passed"] is True


def state(client, headers):
    """The state and whether the learner can acknowledge; other fields have their own tests."""
    body = client.get("/me/signoff", headers=headers).json()
    return {"state": body["state"], "can_acknowledge": body["can_acknowledge"]}


def test_signoff_endpoints_need_the_right_login(client):
    assert client.get("/me/signoff").status_code == 401
    assert client.post("/me/signoff/acknowledge").status_code == 401
    assert client.get("/me/signoff", headers=hr_headers(client)).status_code == 401  # an HR token is not a learner's
    learner = learner_headers(client)
    assert client.get("/hr/signoffs", headers=learner).status_code == 401
    assert client.post("/hr/learners/1/signoff/approve", headers=learner).status_code == 401
    assert client.post("/hr/learners/1/signoff/coaching", headers=learner).status_code == 401
    assert client.get("/hr/signoffs").status_code == 401


def test_a_learner_cannot_acknowledge_before_finishing_orientation(client):
    h = learner_headers(client)
    assert state(client, h) == {"state": "not_ready", "can_acknowledge": False}
    r = client.post("/me/signoff/acknowledge", headers=h)
    assert r.status_code == 409 and r.json()["detail"] == "Finish every orientation chapter before you acknowledge it."
    assert client.get("/hr/signoffs", headers=hr_headers(client)).json() == []


def test_acknowledge_then_hr_approves_and_nothing_is_left_waiting(client):
    h = learner_headers(client)
    finish_orientation(client, h)
    assert state(client, h) == {"state": "ready", "can_acknowledge": True}
    assert client.post("/me/signoff/acknowledge", headers=h).json()["state"] == "waiting"
    assert client.post("/me/signoff/acknowledge", headers=h).status_code == 409  # not twice

    hr = hr_headers(client)
    (waiting,) = client.get("/hr/signoffs", headers=hr).json()
    assert waiting["employee_number"] == "TEST-1" and waiting["learner_id"] == 1
    assert client.post(f"/hr/learners/{waiting['learner_id']}/signoff/approve", headers=hr).json() == {"state": "approved"}
    assert client.get("/hr/signoffs", headers=hr).json() == []
    assert state(client, h) == {"state": "approved", "can_acknowledge": False}
    assert client.post("/hr/learners/1/signoff/approve", headers=hr).status_code == 409  # nothing left to review


def test_coaching_sends_the_learner_back_to_acknowledge_again(client):
    h = learner_headers(client)
    finish_orientation(client, h)
    client.post("/me/signoff/acknowledge", headers=h)
    hr = hr_headers(client)
    assert client.post("/hr/learners/1/signoff/coaching", json=COACHING, headers=hr).json() == {"state": "coaching"}
    assert state(client, h) == {"state": "coaching", "can_acknowledge": True}
    assert client.get("/me/signoff", headers=h).json()["comment"] == "Practice handoffs"  # the learner sees why
    assert client.get("/hr/signoffs", headers=hr).json() == []
    assert client.post("/me/signoff/acknowledge", headers=h).json()["state"] == "waiting"


def test_reviewing_someone_who_is_not_waiting_or_does_not_exist_is_refused(client):
    hr = hr_headers(client)
    not_waiting = client.post("/hr/learners/1/signoff/approve", headers=hr)
    assert not_waiting.status_code == 409 and not_waiting.json()["detail"] == "This learner is not waiting for review."
    assert client.post("/hr/learners/1/signoff/coaching", json=COACHING, headers=hr).status_code == 409
    assert client.post("/hr/learners/999/signoff/approve", headers=hr).status_code == 404


def test_coaching_needs_a_comment(client):
    h = learner_headers(client)
    finish_orientation(client, h)
    client.post("/me/signoff/acknowledge", headers=h)
    hr = hr_headers(client)
    for body in ({}, {"comment": "   "}, {"comment": "x" * 401}):
        assert client.post("/hr/learners/1/signoff/coaching", json=body, headers=hr).status_code == 422
    assert state(client, h)["state"] == "waiting"  # nothing was recorded
