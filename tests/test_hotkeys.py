from __future__ import annotations

from app.input.hotkeys import bindings, clean_key, clean_map
from app.input.keymap import PAD_KEYS


def test_default_bindings_cover_every_pad() -> None:
    assert bindings({}) == PAD_KEYS


def test_saved_key_replaces_the_default() -> None:
    mapping = bindings({"C3": "a"})
    assert mapping["C3"] == "a"
    assert mapping["C#3"] == "2"


def test_cleared_key_leaves_the_pad_unbound() -> None:
    mapping = bindings({"C3": ""})
    assert "C3" not in mapping
    assert mapping["C#3"] == "2"


def test_saved_map_ignores_unknown_pads_and_bad_keys() -> None:
    cleaned = clean_map({"C3": "a", "C#3": "ab", "D3": 4, "nonsense": "x"})
    assert cleaned == {"C3": "a", "C#3": "", "D3": ""}


def test_saved_map_keeps_the_first_pad_for_a_reused_key() -> None:
    cleaned = clean_map({"C3": "a", "C#3": "a"})
    assert cleaned == {"C3": "a"}


def test_keys_are_read_as_single_characters() -> None:
    assert clean_key(" J ") == "j"
    assert clean_key("") == ""
    assert clean_key("space bar") == ""
    assert clean_key(" ") == ""
