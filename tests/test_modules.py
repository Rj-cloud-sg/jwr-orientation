import json

import pytest

from app.services.content import InvalidContentError
from app.services.modules import UnknownModuleError, list_modules, load_module

QUIZ = {
    "id": "scenario-x",
    "title": "T",
    "quiz": {"questions": [{"id": "q1", "prompt": "?", "options": {"A": "a", "B": "b"}, "correct": "A", "explanation": "e"}]},
}


def module(**changes):
    base = {
        "id": "m-1", "track": "orientation", "title": "M", "order": 1,
        "items": [
            {"id": "read", "type": "lesson", "title": "L", "body": ["p1"]},
            {"id": "vid", "type": "video", "title": "V", "src": "/media/a.mp4", "transcript": "t"},
            {"id": "q", "type": "quiz", "title": "Q", "scenario_id": "scenario-x"},
        ],
    }
    base.update(changes)
    return base


@pytest.fixture
def dirs(tmp_path):
    mods, scens = tmp_path / "modules", tmp_path / "scenarios"
    mods.mkdir()
    scens.mkdir()
    (scens / "scenario-x.json").write_text(json.dumps(QUIZ))
    return mods, scens


def write(mods, data, name=None):
    (mods / f"{name or data['id']}.json").write_text(json.dumps(data))


def test_loads_a_valid_module(dirs):
    mods, scens = dirs
    write(mods, module())
    m = load_module("m-1", mods, scens)
    assert [i.type for i in m.items] == ["lesson", "video", "quiz"]


@pytest.mark.parametrize("bad", ["../secret", "M-1", "a/b", ""])
def test_unsafe_ids_are_treated_as_unknown(dirs, bad):
    mods, scens = dirs
    with pytest.raises(UnknownModuleError):
        load_module(bad, mods, scens)


def test_missing_module_is_unknown(dirs):
    mods, scens = dirs
    with pytest.raises(UnknownModuleError):
        load_module("nope", mods, scens)


def test_quiz_pointing_at_a_missing_scenario_is_rejected(dirs):
    mods, scens = dirs
    data = module()
    data["items"][2]["scenario_id"] = "ghost"
    write(mods, data)
    with pytest.raises(InvalidContentError, match="ghost"):
        load_module("m-1", mods, scens)


@pytest.mark.parametrize("src", ["https://evil.example/a.mp4", "/media/../x.mp4", "media/a.mp4", "/other/a.mp4"])
def test_video_src_must_stay_under_media(dirs, src):
    mods, scens = dirs
    data = module()
    data["items"][1]["src"] = src
    write(mods, data)
    with pytest.raises(InvalidContentError):
        load_module("m-1", mods, scens)


def test_duplicate_item_ids_empty_items_and_unknown_type_are_rejected(dirs):
    mods, scens = dirs
    dup = module()
    dup["items"][1]["id"] = "read"
    unknown = module()
    unknown["items"][0]["type"] = "poem"
    for i, data in enumerate([dup, module(items=[]), unknown]):
        write(mods, dict(data, id=f"bad-{i}"))
        with pytest.raises(InvalidContentError):
            load_module(f"bad-{i}", mods, scens)


def test_file_name_must_match_the_id(dirs):
    mods, scens = dirs
    write(mods, module(), name="other-name")
    with pytest.raises(InvalidContentError, match="differ"):
        load_module("other-name", mods, scens)


def test_video_without_a_transcript_is_rejected(dirs):
    mods, scens = dirs
    data = module()
    del data["items"][1]["transcript"]
    write(mods, data)
    with pytest.raises(InvalidContentError):
        load_module("m-1", mods, scens)


def test_list_orders_orientation_before_training_then_by_order(dirs):
    mods, scens = dirs
    write(mods, module(id="t-1", track="training", order=1))
    write(mods, module(id="o-2", order=2))
    write(mods, module(id="o-1", order=1))
    assert [m.id for m in list_modules(mods, scens)] == ["o-1", "o-2", "t-1"]


def test_list_of_a_missing_directory_is_empty(tmp_path):
    assert list_modules(tmp_path / "none", tmp_path) == []
