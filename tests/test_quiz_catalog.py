import json

from app.services.modules import quiz_catalog
from tests.test_hr_api import client, learner_headers  # noqa: F401
from tests.test_track_filter import dirs  # noqa: F401


def test_catalog_numbers_quizzes_in_course_order_and_keeps_the_first_place(dirs):
    catalog = quiz_catalog(*dirs)
    assert {k: v.position for k, v in catalog.items()} == {"s-1": 1, "s-2": 2}  # s-1 is also in t-2
    assert catalog["s-1"].title == "T"


def test_my_results_have_titles_in_course_order(client):
    rows = client.get("/me/results", headers=learner_headers(client)).json()
    assert [r["scenario_id"] for r in rows] == ["scenario-1", "final-assessment"]
    assert rows[1]["title"] == "Final assessment (sample content)" and rows[1]["module_order"] == 2


def test_a_quiz_that_left_the_course_still_shows_without_a_title(client, monkeypatch):
    monkeypatch.setattr("app.routers.me.quiz_catalog", lambda: {})
    rows = client.get("/me/results", headers=learner_headers(client)).json()
    assert rows and all(r["title"] is None for r in rows)


def test_progress_says_which_modules_are_locked(client):
    body = client.get("/me/progress", headers=learner_headers(client)).json()
    assert [m["locked"] for m in body["tracks"][0]["modules"]] == [False, True]
