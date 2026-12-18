from tests.test_hr_api import client  # noqa: F401  (reuse the fixture)
from tests.helpers import unlock_orientation


def hr_headers(client):
    r = client.post("/hr/login", json={"username": "hr-demo", "password": "hr-password-1"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def learner_headers(client, unlock=True):
    r = client.post("/login", json={"employee_number": "TEST-1", "access_code": "123456"})
    headers = {"Authorization": f"Bearer {r.json()['access_token']}"}
    if unlock:
        unlock_orientation(client, headers)
    return headers


def add(client, number="NEW-1", name="New Person", headers=None):
    return client.post(
        "/hr/learners",
        json={"employee_number": number, "full_name": name},
        headers=headers or hr_headers(client),
    )


def test_hr_adds_a_learner_who_can_then_log_in(client):
    r = add(client)
    assert r.status_code == 201
    body = r.json()
    assert body["full_name"] == "New Person"
    login = client.post("/login", json={"employee_number": "NEW-1", "access_code": body["access_code"]})
    assert login.status_code == 200


def test_response_is_not_cacheable_and_has_no_hash(client):
    r = add(client)
    assert r.headers["cache-control"] == "no-store"
    assert "hash" not in r.text


def test_learner_token_cannot_add_learners(client):
    assert add(client, headers=learner_headers(client)).status_code == 401


def test_no_token_cannot_add_learners(client):
    r = client.post("/hr/learners", json={"employee_number": "X-1", "full_name": "X"})
    assert r.status_code == 401


def test_duplicate_employee_number_is_409(client):
    assert add(client).status_code == 201
    assert add(client).status_code == 409


def test_blank_name_and_bad_employee_number_are_rejected(client):
    assert add(client, name="   ").status_code == 422
    assert add(client, number="has space").status_code == 422
    assert add(client, number="").status_code == 422


def test_reset_code_returns_a_working_new_code(client):
    first = add(client).json()
    r = client.post(f"/hr/learners/{first['id']}/reset-code", headers=hr_headers(client))
    assert r.status_code == 200
    new = r.json()["access_code"]
    assert new != first["access_code"]
    old_login = client.post("/login", json={"employee_number": "NEW-1", "access_code": first["access_code"]})
    new_login = client.post("/login", json={"employee_number": "NEW-1", "access_code": new})
    assert (old_login.status_code, new_login.status_code) == (401, 200)


def test_reset_code_unknown_learner_is_404(client):
    r = client.post("/hr/learners/9999/reset-code", headers=hr_headers(client))
    assert r.status_code == 404


def test_learner_token_cannot_reset_codes(client):
    r = client.post("/hr/learners/1/reset-code", headers=learner_headers(client))
    assert r.status_code == 401


def test_summary_lists_a_new_learner_as_not_started(client):
    add(client)
    rows = client.get("/hr/summary", headers=hr_headers(client)).json()
    new = next(r for r in rows if r["employee_number"] == "NEW-1")
    assert new["started"] is False and new["attempts"] == 0
    assert new["best_correct"] is None


def test_question_stats_endpoint(client):
    from tests.test_hr_api import KEY

    headers = learner_headers(client)
    client.post("/attempts", json={"scenario_id": "scenario-1", "answers": dict(KEY, q3="C")}, headers=headers)
    r = client.get("/hr/scenarios/scenario-1/question-stats", headers=hr_headers(client))
    assert r.status_code == 200
    stats = r.json()
    assert stats[0]["question_id"] == "q3" and stats[0]["miss_rate"] == 1.0
    assert "answers" not in r.text  # aggregate only


def test_question_stats_needs_hr_and_a_real_scenario(client):
    assert client.get("/hr/scenarios/scenario-1/question-stats").status_code == 401
    assert client.get("/hr/scenarios/scenario-1/question-stats", headers=learner_headers(client)).status_code == 401
    assert client.get("/hr/scenarios/nope/question-stats", headers=hr_headers(client)).status_code == 404
