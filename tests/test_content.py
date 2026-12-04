import pytest

from app.services.content import (
    InvalidContentError, ScenarioNotFoundError, answer_key, load_scenario,
)
from app.services.grading import grade_quiz


def test_loads_placeholder_scenario():
    scenario = load_scenario("scenario-1")
    assert scenario.id == "scenario-1"
    assert len(scenario.quiz.questions) == 5


def test_answer_key_works_with_grader():
    key = answer_key(load_scenario("scenario-1"))
    result = grade_quiz(dict(key), key)
    assert result.perfect


def test_unknown_scenario_raises():
    with pytest.raises(ScenarioNotFoundError):
        load_scenario("does-not-exist")


def test_path_traversal_is_rejected():
    with pytest.raises(ScenarioNotFoundError):
        load_scenario("../../etc/passwd")


def test_correct_answer_must_be_an_option(tmp_path):
    (tmp_path / "bad.json").write_text(
        '{"id":"bad","title":"t","quiz":{"questions":[{"id":"q1","prompt":"p",'
        '"options":{"A":"a"},"correct":"Z","explanation":"e"}]}}'
    )
    with pytest.raises(InvalidContentError):
        load_scenario("bad", content_dir=tmp_path)