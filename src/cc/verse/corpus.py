"""Loading the inspiring set.

The corpus is the "Sadness and War" set assembled for Assignment 1 -- poems
chosen, per the logbook, to "reflect the experiences of those affected most by
recent events". See ``data/corpus/SOURCES.md`` for per-poem attribution.
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
DEFAULT_CORPUS = ROOT / "data" / "corpus" / "poemsCC.txt"


def load_text(path: Path | str | None = None) -> str:
    """The corpus as one string."""
    return Path(path or DEFAULT_CORPUS).read_text(encoding="utf-8", errors="replace")


def load_lines(path: Path | str | None = None) -> list[str]:
    """The corpus as a list of non-empty, stripped lines."""
    return [ln.strip() for ln in load_text(path).splitlines() if ln.strip()]
