from app.services.content import list_scenario_ids, load_scenario


def test_every_real_question_has_exactly_four_options_a_to_d():
    # Test fixtures may use fewer options; the content files that ship must follow the house format.
    for scenario_id in list_scenario_ids():
        for question in load_scenario(scenario_id).quiz.questions:
            assert set(question.options) == {"A", "B", "C", "D"}, f"{scenario_id}/{question.id}"
