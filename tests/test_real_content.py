"""Checks on the content files that ship. Every other test uses the small sample course in tests/content."""
from pathlib import Path

import pytest

from app.services.content import list_scenario_ids, load_scenario, pass_threshold
from app.services.modules import list_modules, quiz_catalog

CONTENT = Path(__file__).resolve().parents[1] / "content"
MODULES, SCENARIOS = CONTENT / "modules", CONTENT / "scenarios"


@pytest.mark.parametrize("scenario_id", list_scenario_ids(SCENARIOS))
def test_every_real_quiz_follows_the_house_format(scenario_id):
    scenario = load_scenario(scenario_id, SCENARIOS)
    assert pass_threshold(scenario) == 0.8
    for question in scenario.quiz.questions:
        assert set(question.options) == {"A", "B", "C", "D"}, question.id
        assert len(set(question.options.values())) == 4, f"{question.id} repeats an answer"
        if question.image:
            assert (CONTENT / question.image.src.removeprefix("/")).is_file(), question.id


def test_the_real_orientation_has_thirteen_modules_in_order():
    modules = list_modules(MODULES, SCENARIOS)
    assert [m.order for m in modules] == list(range(1, 14))
    assert {m.track for m in modules} == {"orientation"}


def test_every_real_quiz_is_used_and_the_final_comes_last():
    catalog = quiz_catalog(MODULES, SCENARIOS)
    assert set(catalog) == set(list_scenario_ids(SCENARIOS))
    assert len(catalog) == 21
    assert max(catalog, key=lambda s: catalog[s].position) == "orientation-final"


def test_the_final_has_jwrs_two_safety_questions():
    questions = load_scenario("orientation-final", SCENARIOS).quiz.questions
    assert [q.id for q in questions if q.critical] == ["q8", "q9"]
