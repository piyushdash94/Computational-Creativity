"""MIDI tokenisation with a round-trip that survives it.

The original pair of scripts (``reference/originals/midi_tokenize.py`` and
``midi_detokenize.py``) reduced a MIDI file to a list of pitch numbers::

    if msg.type == 'note_on':
        tokens.append(str(msg.note))

and rebuilt it by giving every note a fixed velocity of 64 and a fixed duration
of 480 ticks. Every other musical property was discarded. Measured on
``data/midi_still_dre.mid``:

======================  ==========  ==================
property                original    old round-trip
======================  ==========  ==================
duration                92.2 s      608.5 s
tracks                  4           1
ticks per beat          192         480
distinct velocities     96, 127     64
tempo / time signature  present     dropped
======================  ==========  ==================

The pitches were right and nothing else was, so the reconstruction ran six and
a half times too long in a single flat instrument voice.

This module keeps what makes the notes music: onset spacing, duration,
velocity, per-track instrument, and the file's own timing header. The token
stream is still plain text, one note per token, so it remains usable as
training data for a sequence model:

    pitch,velocity,duration,delta

``delta`` is ticks since the previous onset in the same track, which is what
makes rhythm survive; ``duration`` is ticks from note-on to note-off.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import mido

DEFAULT_TEMPO = 500_000  # microseconds per beat, the MIDI default (120 bpm)


@dataclass
class Note:
    pitch: int
    velocity: int
    duration: int
    delta: int

    def token(self) -> str:
        return f"{self.pitch},{self.velocity},{self.duration},{self.delta}"

    @classmethod
    def parse(cls, token: str) -> "Note":
        pitch, velocity, duration, delta = (int(x) for x in token.split(","))
        return cls(pitch, velocity, duration, delta)


@dataclass
class Track:
    name: str
    program: int
    channel: int
    notes: list[Note]


@dataclass
class Song:
    """A whole MIDI file, reduced to what we can faithfully rebuild."""

    ticks_per_beat: int
    tempo: int
    time_signature: tuple[int, int] | None
    tracks: list[Track]

    # ------------------------------------------------------------ reading

    @classmethod
    def from_midi(cls, path: Path | str) -> "Song":
        midi = mido.MidiFile(str(path))
        tempo = DEFAULT_TEMPO
        time_signature = None
        tracks: list[Track] = []

        for raw in midi.tracks:
            name = ""
            program = 0
            channel = 0
            # Absolute tick position of each event, so note_on can be paired
            # with its note_off regardless of what lies between them.
            now = 0
            pending: dict[tuple[int, int], tuple[int, int]] = {}
            events: list[tuple[int, Note]] = []

            for msg in raw:
                now += msg.time
                if msg.type == "set_tempo":
                    tempo = msg.tempo
                elif msg.type == "time_signature":
                    time_signature = (msg.numerator, msg.denominator)
                elif msg.type == "track_name":
                    name = msg.name
                elif msg.type == "program_change":
                    program = msg.program
                    channel = msg.channel
                elif msg.type == "note_on" and msg.velocity > 0:
                    pending[(msg.channel, msg.note)] = (now, msg.velocity)
                elif msg.type == "note_off" or (
                    msg.type == "note_on" and msg.velocity == 0
                ):
                    # A note_on with velocity 0 is a note_off; files in the
                    # wild use both spellings and the original handled neither.
                    key = (msg.channel, msg.note)
                    if key in pending:
                        start, velocity = pending.pop(key)
                        events.append(
                            (start, Note(msg.note, velocity, now - start, 0))
                        )

            events.sort(key=lambda e: e[0])
            previous = 0
            notes = []
            for start, note in events:
                note.delta = start - previous
                previous = start
                notes.append(note)

            if notes:
                tracks.append(Track(name, program, channel, notes))

        return cls(midi.ticks_per_beat, tempo, time_signature, tracks)

    # ------------------------------------------------------------ writing

    def to_midi(self, path: Path | str) -> Path:
        midi = mido.MidiFile(type=1, ticks_per_beat=self.ticks_per_beat)

        meta = mido.MidiTrack()
        meta.append(mido.MetaMessage("set_tempo", tempo=self.tempo, time=0))
        if self.time_signature:
            numerator, denominator = self.time_signature
            meta.append(
                mido.MetaMessage(
                    "time_signature",
                    numerator=numerator,
                    denominator=denominator,
                    time=0,
                )
            )
        midi.tracks.append(meta)

        for track in self.tracks:
            out = mido.MidiTrack()
            if track.name:
                out.append(mido.MetaMessage("track_name", name=track.name, time=0))
            out.append(
                mido.Message(
                    "program_change",
                    program=track.program,
                    channel=track.channel,
                    time=0,
                )
            )

            # Build absolute-time events, then convert back to deltas. Doing it
            # in absolute time is what allows overlapping notes (chords, held
            # notes) to survive; emitting note_on/note_off in pairs, as the
            # original did, silently serialises every chord into an arpeggio.
            events: list[tuple[int, int, int, int]] = []  # (tick, order, pitch, vel)
            now = 0
            for note in track.notes:
                now += note.delta
                events.append((now, 1, note.pitch, note.velocity))
                events.append((now + note.duration, 0, note.pitch, 0))

            events.sort(key=lambda e: (e[0], e[1]))
            previous = 0
            for tick, is_on, pitch, velocity in events:
                out.append(
                    mido.Message(
                        "note_on" if is_on else "note_off",
                        note=pitch,
                        velocity=velocity,
                        channel=track.channel,
                        time=tick - previous,
                    )
                )
                previous = tick

            midi.tracks.append(out)

        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        midi.save(str(path))
        return path

    # ------------------------------------------------------------- tokens

    def to_tokens(self) -> str:
        """The song as text. The header carries what the notes cannot."""
        lines = [
            f"#ticks_per_beat {self.ticks_per_beat}",
            f"#tempo {self.tempo}",
        ]
        if self.time_signature:
            lines.append(
                f"#time_signature {self.time_signature[0]}/{self.time_signature[1]}"
            )
        for track in self.tracks:
            lines.append(f"#track program={track.program} channel={track.channel} "
                         f"name={track.name}")
            lines.append(" ".join(note.token() for note in track.notes))
        return "\n".join(lines) + "\n"

    @classmethod
    def from_tokens(cls, text: str) -> "Song":
        ticks_per_beat = 480
        tempo = DEFAULT_TEMPO
        time_signature = None
        tracks: list[Track] = []
        pending: Track | None = None

        for line in text.splitlines():
            line = line.strip()
            if not line:
                continue
            if line.startswith("#ticks_per_beat"):
                ticks_per_beat = int(line.split()[1])
            elif line.startswith("#tempo"):
                tempo = int(line.split()[1])
            elif line.startswith("#time_signature"):
                numerator, denominator = line.split()[1].split("/")
                time_signature = (int(numerator), int(denominator))
            elif line.startswith("#track"):
                fields = dict(
                    part.split("=", 1) for part in line[len("#track "):].split(" ", 2)
                    if "=" in part
                )
                pending = Track(
                    name=fields.get("name", ""),
                    program=int(fields.get("program", 0)),
                    channel=int(fields.get("channel", 0)),
                    notes=[],
                )
                tracks.append(pending)
            elif pending is not None:
                pending.notes.extend(Note.parse(t) for t in line.split())

        return cls(ticks_per_beat, tempo, time_signature, tracks)


def tokenize(midi_path: Path | str, out_path: Path | str) -> Path:
    """MIDI file -> token text file."""
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(Song.from_midi(midi_path).to_tokens(), encoding="utf-8")
    return out_path


def detokenize(token_path: Path | str, out_path: Path | str) -> Path:
    """Token text file -> MIDI file."""
    text = Path(token_path).read_text(encoding="utf-8")
    return Song.from_tokens(text).to_midi(out_path)
