from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

PITCH_CLASSES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")
LETTERS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

QUALITIES = {
    (0, 4, 7): "",
    (0, 3, 7): "m",
    (0, 3, 6): "dim",
    (0, 4, 8): "aug",
    (0, 2, 7): "sus2",
    (0, 5, 7): "sus4",
    (0, 4, 7, 10): "7",
    (0, 4, 7, 11): "maj7",
    (0, 3, 7, 10): "m7",
    (0, 3, 6, 10): "m7b5",
    (0, 3, 6, 9): "dim7",
    (0, 3, 7, 11): "mMaj7",
    (0, 4, 8, 10): "7#5",
    (0, 5, 7, 10): "7sus4",
}


@dataclass(frozen=True)
class Chord:
    label: str
    notes: tuple[str, ...]


def midi_of(pad_id: str) -> int | None:
    text = str(pad_id or "").strip()
    if not text:
        return None
    letter = text[0].upper()
    if letter not in LETTERS:
        return None
    semitone = LETTERS[letter]
    index = 1
    while index < len(text) and text[index] in "#b":
        semitone += 1 if text[index] == "#" else -1
        index += 1
    digits = text[index:]
    if not digits or not digits.lstrip("-").isdigit():
        return None
    return (int(digits) + 1) * 12 + semitone


def describe(pad_ids: Iterable[str]) -> Chord:
    found: dict[int, str] = {}
    for pad_id in pad_ids:
        midi = midi_of(pad_id)
        if midi is not None:
            found.setdefault(midi, str(pad_id).strip().upper())
    if not found:
        return Chord("", ())
    order = sorted(found)
    names = tuple(found[midi] for midi in order)
    if len(order) == 1:
        return Chord(names[0], names)
    bass = order[0]
    for root in order:
        shape = tuple(sorted({(midi - root) % 12 for midi in order}))
        quality = QUALITIES.get(shape)
        if quality is None:
            continue
        label = f"{PITCH_CLASSES[root % 12]}{quality}"
        if root != bass:
            label = f"{label}/{PITCH_CLASSES[bass % 12]}"
        return Chord(label, names)
    return Chord(" ".join(PITCH_CLASSES[midi % 12] for midi in order), names)
