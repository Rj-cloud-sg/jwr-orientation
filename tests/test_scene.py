import json

import pytest
from pydantic import ValidationError

from app.services.content import InvalidContentError, Question, load_scenario
from tests.helpers import unlock_orientation  # noqa: F401
from tests.test_hr_api import client, learner_headers  # noqa: F401

CHECK = "/scenarios/scenario-1/questions/{q}/check"
PIC = {"src": "/media/room.webp", "alt": "A kitchen with a table by the window."}
CLUE = {"id": "pills", "x": 10, "y": 20, "label": "Pill bottle", "text": "The name on the label is not the resident's."}


def base(**extra):
    return dict(id="q1", prompt="?", options={"A": "a", "B": "b", "C": "c"}, correct="B", explanation="e", **extra)


# --- content rules -------------------------------------------------------------------------------

def test_a_plain_question_has_no_scene_fields():
    q = Question(**base())
    assert q.image is None and q.clues is None and q.coaching is None


def test_a_scene_question_is_accepted():
    q = Question(**base(image=PIC, clues=[CLUE], coaching={"A": "no", "C": "also no"}))
    assert q.clues[0].x == 10


@pytest.mark.parametrize("extra", [
    {"clues": [CLUE]},                                                      # clues without an image
    {"image": PIC, "clues": [dict(CLUE, x=101)]},                           # off the picture
    {"image": PIC, "clues": [dict(CLUE, y=-1)]},
    {"image": PIC, "clues": [CLUE, CLUE]},                                  # the same clue id twice
    {"image": PIC, "clues": [dict(CLUE, text="  ")]},                       # empty clue text
    {"image": PIC, "clues": [dict(CLUE, id="Bad Id")]},                     # unsafe clue id
    {"image": {"src": "/media/../secret.png", "alt": "x"}},                 # path outside /media
    {"image": {"src": "https://example.com/a.png", "alt": "x"}},            # not served by us
    {"image": {"src": "/media/room.webp", "alt": "  "}},                    # empty alt text
    {"coaching": {"A": "no"}},                                              # wrong option C has no coaching
    {"coaching": {"A": "no", "C": "no", "Z": "no"}},                        # coaching for an option that is not there
])
def test_bad_scene_fields_are_rejected(extra):
    with pytest.raises(ValidationError):
        Question(**base(**extra))


def test_a_bad_scene_file_fails_loudly_when_loaded(tmp_path):
    bad = {"id": "s-1", "title": "T", "quiz": {"questions": [base(coaching={"A": "no"})]}}
    (tmp_path / "s-1.json").write_text(json.dumps(bad))
    with pytest.raises(InvalidContentError):
        load_scenario("s-1", tmp_path)


# --- the quiz the browser sees ---------------------------------------------------------------------

def test_public_quiz_marks_scene_questions_without_giving_anything_away(client):
    r = client.get("/scenarios/scenario-1/quiz", headers=learner_headers(client))
    q1, q3 = r.json()["questions"][0], r.json()["questions"][2]
    assert q1["instant_feedback"] is True
    assert q1["image"]["src"] == "/media/scene-placeholder.svg" and q1["image"]["alt"]
    assert len(q1["clues"]) == 3 and all(c["label"] and c["text"] for c in q1["clues"])
    assert q3["clues"] is None
    assert q3["instant_feedback"] is False and q3["image"] is None
    assert "Placeholder coaching" not in r.text  # coaching text only comes from /check
    assert '"correct"' not in r.text and "explanation" not in r.text


# --- /check: one choice at a time --------------------------------------------------------------------

def test_a_wrong_choice_gets_its_coaching(client):
    r = client.post(CHECK.format(q="q1"), json={"option": "A"}, headers=learner_headers(client))
    assert r.status_code == 200
    assert r.json() == {"correct": False, "message": "Placeholder coaching: this choice is not the best first step."}


def test_the_right_choice_gets_the_explanation(client):
    r = client.post(CHECK.format(q="q1"), json={"option": "B"}, headers=learner_headers(client))
    assert r.json() == {"correct": True, "message": "Placeholder explanation."}


def test_check_does_not_save_an_attempt(client):
    h = learner_headers(client)
    client.post(CHECK.format(q="q1"), json={"option": "B"}, headers=h)
    assert all(row["attempts"] == 0 for row in client.get("/me/results", headers=h).json())


def test_check_needs_a_login(client):
    assert client.post(CHECK.format(q="q1"), json={"option": "A"}).status_code == 401


def test_check_is_refused_while_the_quiz_is_locked(client):
    r = client.post(CHECK.format(q="q1"), json={"option": "A"}, headers=learner_headers(client, unlock=False))
    assert r.status_code == 409 and r.json()["detail"] == "Finish the lesson and video before this quiz."


def test_check_refuses_bad_requests(client):
    h = learner_headers(client)
    assert client.post(CHECK.format(q="q3"), json={"option": "A"}, headers=h).status_code == 409  # plain question
    assert client.post(CHECK.format(q="nope"), json={"option": "A"}, headers=h).status_code == 404
    assert client.post(CHECK.format(q="q1"), json={"option": "Z"}, headers=h).status_code == 422
    assert client.post("/scenarios/nope/questions/q1/check", json={"option": "A"}, headers=h).status_code == 404
