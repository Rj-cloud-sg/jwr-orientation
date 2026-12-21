from tests.test_hr_api import KEY, client, hr_headers, learner_headers  # noqa: F401


def complete(client, headers, item):
    return client.post(f"/me/modules/orientation-1/items/{item}/complete", headers=headers)


def test_progress_endpoints_need_a_learner_login(client):
    calls = [
        client.get("/me/progress"),
        client.get("/me/modules/orientation-1/progress"),
        client.post("/me/modules/orientation-1/items/welcome/complete"),
        client.put("/me/modules/orientation-1/items/check/draft", json={"answers": {}}),
        client.get("/me/progress", headers=hr_headers(client)),
    ]
    assert [c.status_code for c in calls] == [401] * 5


def test_fresh_learner_sees_zero_progress_and_a_resume_point(client):
    body = client.get("/me/progress", headers=learner_headers(client, unlock=False)).json()
    (track,) = body["tracks"]
    assert (track["track"], track["quizzes_passed"], track["quizzes_total"], track["percent"]) == ("orientation", 0, 2, 0)
    assert body["resume"] == {"module_id": "orientation-1", "item_id": "welcome"}


def test_items_must_be_finished_in_order(client):
    h = learner_headers(client, unlock=False)
    assert complete(client, h, "intro-video").status_code == 409
    r = complete(client, h, "welcome")
    assert r.status_code == 200
    assert [(i["item_id"], i["done"], i["locked"]) for i in r.json()["items"]] == [
        ("welcome", True, False), ("intro-video", False, False), ("check", False, True)]
    assert complete(client, h, "intro-video").status_code == 200
    assert complete(client, h, "check").status_code == 409  # quizzes are done by passing


def test_unknown_module_or_item_is_404(client):
    h = learner_headers(client, unlock=False)
    assert client.get("/me/modules/nope/progress", headers=h).status_code == 404
    assert client.post("/me/modules/orientation-1/items/nope/complete", headers=h).status_code == 404


def test_draft_round_trip_then_submitting_finishes_the_chapter(client):
    h = learner_headers(client, unlock=False)
    path = "/me/modules/orientation-1/items/check/draft"
    assert client.put(path, json={"answers": {"q1": "A"}}, headers=h).status_code == 409  # still locked
    complete(client, h, "welcome")
    complete(client, h, "intro-video")
    assert client.put(path, json={"answers": {"q1": "Z"}}, headers=h).status_code == 422
    assert client.put(path, json={"answers": {"q1": "A", "q2": "B"}}, headers=h).status_code == 204
    detail = client.get("/me/modules/orientation-1/progress", headers=h).json()
    assert detail["items"][2]["draft"] == {"q1": "A", "q2": "B"}

    attempt = client.post("/attempts", json={"scenario_id": "scenario-1", "answers": KEY}, headers=h)
    assert attempt.json()["passed"] is True
    detail = client.get("/me/modules/orientation-1/progress", headers=h).json()
    assert detail["items"][2]["draft"] is None and detail["complete"] is True
    body = client.get("/me/progress", headers=h).json()
    # Chapter 1 is done; the final assessment in chapter 2 is what is left.
    assert body["tracks"][0]["percent"] == 50
    assert body["resume"] == {"module_id": "orientation-2", "item_id": "final"}


def test_a_locked_quiz_cannot_be_submitted(client):
    h = learner_headers(client, unlock=False)
    locked = client.post("/attempts", json={"scenario_id": "scenario-1", "answers": KEY}, headers=h)
    assert locked.status_code == 409
    assert locked.json()["detail"] == "Finish the lesson and video before this quiz."
    assert all(row["attempts"] == 0 for row in client.get("/me/results", headers=h).json())  # nothing was saved

    complete(client, h, "welcome")
    assert client.post("/attempts", json={"scenario_id": "scenario-1", "answers": KEY}, headers=h).status_code == 409
    complete(client, h, "intro-video")
    ok = client.post("/attempts", json={"scenario_id": "scenario-1", "answers": KEY}, headers=h)
    assert ok.status_code == 200 and ok.json()["passed"] is True
