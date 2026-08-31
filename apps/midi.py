"""midi -- tokenise, rebuild and continue MIDI files.

    python apps/midi.py roundtrip data/midi_still_dre.mid
    python apps/midi.py continue  data/midi_still_dre.mid --length 64
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cc.music.generate import continue_song, novelty  # noqa: E402
from cc.music.midi import Song  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "outputs" / "midi"


def _describe(song: Song, label: str) -> None:
    notes = sum(len(t.notes) for t in song.tracks)
    velocities = sorted({n.velocity for t in song.tracks for n in t.notes})
    print(f"  {label:22s} tracks={len(song.tracks)} notes={notes} "
          f"tpb={song.ticks_per_beat} tempo={song.tempo} velocities={velocities}")


def main() -> None:
    ap = argparse.ArgumentParser(description="MIDI tokenisation and continuation.")
    ap.add_argument("command", choices=["roundtrip", "continue"])
    ap.add_argument("midi", help="source .mid file")
    ap.add_argument("--length", type=int, default=64, help="notes to generate")
    ap.add_argument("--order", type=int, default=2, help="Markov order")
    ap.add_argument("--seed", type=int, default=None)
    args = ap.parse_args()

    OUT.mkdir(parents=True, exist_ok=True)
    stem = Path(args.midi).stem
    song = Song.from_midi(args.midi)
    _describe(song, "source")

    if args.command == "roundtrip":
        tokens = OUT / f"{stem}.tokens.txt"
        tokens.write_text(song.to_tokens(), encoding="utf-8")
        rebuilt_path = Song.from_tokens(tokens.read_text(encoding="utf-8")).to_midi(
            OUT / f"{stem}_roundtrip.mid"
        )
        _describe(Song.from_midi(rebuilt_path), "rebuilt")
        print(f"\n  tokens  -> {tokens}")
        print(f"  midi    -> {rebuilt_path}")
    else:
        new = continue_song(song, length=args.length, order=args.order, seed=args.seed)
        path = new.to_midi(OUT / f"{stem}_markov.mid")
        _describe(new, "generated")
        print(f"\n  novelty {novelty(new.tracks[0].notes, song):.2f} "
              f"(1.0 = nothing copied verbatim)")
        print(f"  midi    -> {path}")


if __name__ == "__main__":
    main()
