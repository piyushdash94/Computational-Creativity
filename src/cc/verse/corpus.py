"""Loading inspiring sets, and discovering the styles available.

Two kinds of corpus live under ``data/corpus``:

``poemsCC.txt``
    The original Assignment 1 inspiring set -- "Sadness and War". Copyrighted
    poetry reproduced as academic source material; see ``SOURCES.md``.

``styles/*.txt``
    Rap inspiring sets, one file per style. These are **original writing**
    created for this repository, not transcriptions of anyone's lyrics, because
    published lyrics are copyrighted and cannot ship here. They are seeds: big
    enough that the generator works out of the box, small enough that you
    should expand them. See ``styles/README.md``.

Styles are discovered from the directory, so adding one is dropping a file in:

    data/corpus/styles/boombap.txt   ->   python apps/cypher.py --style boombap
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CORPUS_DIR = ROOT / "data" / "corpus"
STYLE_DIR = CORPUS_DIR / "styles"
DEFAULT_CORPUS = CORPUS_DIR / "poemsCC.txt"

#: Style name -> one-line description, for anything not self-describing.
STYLE_NOTES = {
    "poetry": "the original Assignment 1 inspiring set (Sadness and War)",
    "mumble": "melodic, repetitive, ad-lib heavy, short bars",
    "storytelling": "narrative, past tense, characters and scenes, long bars",
    "drill": "terse, cold, present tense, sparse imagery",
}


def available_styles() -> dict[str, Path]:
    """Every corpus that can be loaded by name, discovered from disk."""
    styles: dict[str, Path] = {}
    if DEFAULT_CORPUS.exists():
        styles["poetry"] = DEFAULT_CORPUS
    if STYLE_DIR.is_dir():
        for path in sorted(STYLE_DIR.glob("*.txt")):
            styles[path.stem.lower()] = path
    return styles


def resolve(style: str | None = None, path: Path | str | None = None) -> Path:
    """Work out which file to read.

    An explicit ``path`` always wins. Otherwise ``style`` is looked up among the
    discovered styles, and an unknown name raises with the list of real ones
    rather than silently falling back.
    """
    if path is not None:
        return Path(path)
    if not style:
        return DEFAULT_CORPUS

    styles = available_styles()
    key = style.lower()
    if key not in styles:
        known = ", ".join(sorted(styles)) or "none found"
        raise ValueError(f"unknown style {style!r}. Available: {known}")
    return styles[key]


def describe(style: str) -> str:
    """A short description of a style, for help text."""
    return STYLE_NOTES.get(style.lower(), "user-supplied corpus")


def load_text(path: Path | str | None = None, style: str | None = None) -> str:
    """The corpus as one string."""
    target = resolve(style, path)
    if not target.exists():
        raise FileNotFoundError(f"corpus not found: {target}")
    return target.read_text(encoding="utf-8", errors="replace")


def load_lines(path: Path | str | None = None, style: str | None = None) -> list[str]:
    """The corpus as a list of non-empty, stripped lines."""
    return [ln.strip() for ln in load_text(path, style).splitlines() if ln.strip()]


def stats(style: str) -> dict[str, int]:
    """Size of a corpus, for reporting how much there is to work with."""
    lines = load_lines(style=style)
    words = [w for line in lines for w in line.split()]
    return {
        "lines": len(lines),
        "words": len(words),
        "distinct_words": len({w.lower().strip(".,!?;:") for w in words}),
    }
