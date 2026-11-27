from __future__ import annotations

from app.audio.chords import describe, midi_of


def test_midi_of_reads_note_names():
    assert midi_of("C3") == 48
    assert midi_of("C#3") == 49
    assert midi_of("A4") == 69
    assert midi_of("a#3") == 58


def test_midi_of_rejects_unknown_values():
    assert midi_of("") is None
    assert midi_of("preview") is None
    assert midi_of("H3") is None


def test_describe_names_triads():
    assert describe(["C3", "E3", "G3"]).label == "C"
    assert describe(["A3", "C4", "E4"]).label == "Am"
    assert describe(["B3", "D4", "F4"]).label == "Bdim"


def test_describe_names_sevenths():
    assert describe(["C3", "E3", "G3", "A#3"]).label == "C7"
    assert describe(["C3", "E3", "G3", "B3"]).label == "Cmaj7"
    assert describe(["A3", "C4", "E4", "G4"]).label == "Am7"


def test_describe_reports_inversions_over_the_bass():
    assert describe(["G3", "C4", "E4"]).label == "C/G"


def test_describe_ignores_repeated_pitch_classes():
    assert describe(["C3", "C4", "E3", "G3"]).label == "C"
    assert describe(["C3", "C4"]).notes == ("C3", "C4")


def test_describe_handles_single_and_unknown_notes():
    single = describe(["E3"])
    assert single.label == "E3"
    assert single.notes == ("E3",)
    unknown = describe(["C3", "C#3", "E3"])
    assert unknown.label == "C C# E"
    assert unknown.notes == ("C3", "C#3", "E3")


def test_describe_handles_nothing_sounding():
    empty = describe([])
    assert empty.label == ""
    assert empty.notes == ()
