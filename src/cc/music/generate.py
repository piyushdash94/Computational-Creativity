"""Markov continuation over MIDI notes.

The original ``generate_continuations`` did this::

    for i in range(len(tokens) - n + 1):
        continuations.append(tokens[i:i+n])

which returns every sliding window of the input. There is no model and no
sampling: the "generated continuations" are literally slices of the source
file, so the function could only ever reproduce what it was given.

This is the same idea the poetry side already uses -- a Markov chain over a
corpus -- applied to notes instead of words. A note is quantised into a state
so the chain has something to generalise over: exact tick durations would make
almost every state unique and the chain would degenerate into playback, which
is the trap the original fell into by another route.

**A caveat that matters more than the model.** The one MIDI file in this repo
is a looped hip-hop riff: 576 notes per track drawn from just **4 distinct
pitches** and 7 distinct quantised states, and at order 2 only *three* states
in the whole file have more than one possible successor. A Markov chain has
almost nothing to choose between, so its output is necessarily close to the
loop it learned -- :func:`novelty` reports roughly half of a 64-note sample as
a verbatim run.

That is a property of the training data, not a defect here, and no better
model would rescue it. It is worth stating plainly because it is the same
lesson as the rest of this repository: check what your numbers are actually
measuring before concluding the method works. Feeding the chain a folder of
varied MIDI would give it something to generalise from; one loop cannot.
"""

from __future__ import annotations

import random
from collections import defaultdict

from .midi import Note, Song, Track

# Duration and delta buckets in fractions of a beat. Quantising is what lets
# the chain generalise: two eighth-notes a tick apart become the same state.
_GRID = [0, 0.125, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0]


def _quantise(ticks: int, ticks_per_beat: int) -> float:
    beats = ticks / max(ticks_per_beat, 1)
    return min(_GRID, key=lambda g: abs(g - beats))


def _state(note: Note, ticks_per_beat: int) -> tuple:
    return (
        note.pitch,
        _quantise(note.duration, ticks_per_beat),
        _quantise(note.delta, ticks_per_beat),
    )


class NoteChain:
    """A Markov chain over quantised notes."""

    def __init__(self, order: int = 2) -> None:
        self.order = order
        self.transitions: dict[tuple, list[Note]] = defaultdict(list)
        self.starts: list[tuple] = []
        self.ticks_per_beat = 480

    def train(self, song: Song) -> "NoteChain":
        self.ticks_per_beat = song.ticks_per_beat
        for track in song.tracks:
            notes = track.notes
            if len(notes) <= self.order:
                continue
            states = [_state(n, self.ticks_per_beat) for n in notes]
            self.starts.append(tuple(states[: self.order]))
            for i in range(len(notes) - self.order):
                key = tuple(states[i: i + self.order])
                self.transitions[key].append(notes[i + self.order])
        return self

    def generate(self, length: int = 64, seed: int | None = None) -> list[Note]:
        """Sample a new note sequence. Returns [] if the chain never trained."""
        if seed is not None:
            random.seed(seed)
        if not self.transitions or not self.starts:
            return []

        history = list(random.choice(self.starts))
        out: list[Note] = []

        while len(out) < length:
            key = tuple(history[-self.order:])
            options = self.transitions.get(key)
            if not options:
                # Dead end: restart from a known opening rather than stopping
                # short, so the requested length is actually delivered.
                history = list(random.choice(self.starts))
                continue
            note = random.choice(options)
            out.append(Note(note.pitch, note.velocity, note.duration, note.delta))
            history.append(_state(note, self.ticks_per_beat))

        return out


def longest_verbatim_run(generated: list[Note], song: Song) -> int:
    """Longest run of notes the output copies verbatim from any source track."""
    target = [(n.pitch, n.duration, n.delta) for n in generated]
    best = 0
    for track in song.tracks:
        source = [(n.pitch, n.duration, n.delta) for n in track.notes]
        if not source or not target:
            continue
        previous = [0] * (len(source) + 1)
        for i in range(1, len(target) + 1):
            current = [0] * (len(source) + 1)
            for j in range(1, len(source) + 1):
                if target[i - 1] == source[j - 1]:
                    current[j] = previous[j - 1] + 1
                    best = max(best, current[j])
            previous = current
    return best


def novelty(generated: list[Note], song: Song) -> float:
    """Fraction of the output that is *not* part of its longest copied run.

    1.0 means nothing was copied wholesale; 0.0 means the output is the source.
    Reported rather than hidden -- a generator that mostly echoes its training
    data should say so.
    """
    if not generated:
        return 0.0
    return 1.0 - longest_verbatim_run(generated, song) / len(generated)


def continue_song(song: Song, length: int = 64, order: int = 2,
                  seed: int | None = None) -> Song:
    """Generate a new single-track song in the style of ``song``."""
    chain = NoteChain(order=order).train(song)
    notes = chain.generate(length, seed=seed)
    source = song.tracks[0] if song.tracks else None

    return Song(
        ticks_per_beat=song.ticks_per_beat,
        tempo=song.tempo,
        time_signature=song.time_signature,
        tracks=[
            Track(
                name="markov continuation",
                program=source.program if source else 0,
                channel=source.channel if source else 0,
                notes=notes,
            )
        ],
    )
