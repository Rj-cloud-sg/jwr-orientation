from tests.test_hr_api import client, hr_headers, learner_headers  # noqa: F401


def test_modules_require_a_learner_login(client):
    assert client.get("/modules").status_code == 401
    assert client.get("/modules/orientation-1").status_code == 401
    assert client.get("/modules", headers=hr_headers(client)).status_code == 401


def test_list_modules_returns_summaries(client):
    r = client.get("/modules", headers=learner_headers(client))
    assert r.status_code == 200
    first = r.json()[0]
    assert first["id"] == "orientation-1" and first["track"] == "orientation" and first["item_count"] == 3


def test_get_module_returns_items_without_any_answers(client):
    r = client.get("/modules/orientation-1", headers=learner_headers(client))
    assert r.status_code == 200
    items = r.json()["items"]
    assert [i["type"] for i in items] == ["lesson", "video", "quiz"]
    assert items[2]["scenario_id"] == "scenario-1"
    text = r.text
    assert "correct" not in text and "explanation" not in text


def test_unknown_or_unsafe_module_is_404(client):
    h = learner_headers(client)
    assert client.get("/modules/nope", headers=h).status_code == 404
    assert client.get("/modules/..%2Fsecret", headers=h).status_code == 404
