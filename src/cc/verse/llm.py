"""Optional LLM enhancement. The system runs fully without it.

Everything in ``cypher`` and ``poet`` works offline: the Markov chain proposes
lines, and the corpus-trained theme space, the CMU dictionary and the syllable
counter rank them. This module adds two narrow improvements on top, and both
degrade to a no-op when the ``anthropic`` package is missing or no credentials
are configured.

It is deliberately kept narrow. The LLM does not write the verse -- if it did,
none of the Assignment 1 engine would still be doing any work, and the project
would just be a wrapper around someone else's model. It does two things the
corpus genuinely cannot:

``expand_theme``
    The theme space can only know words that appear in the inspiring set. Ask
    for a verse about "betrayal" and it has nothing, because the corpus never
    uses the word. The LLM proposes related words that *are* likely to be in a
    poetry corpus, which the theme space can then look up and score against.

``polish``
    Markov output frequently breaks mid-clause. This repairs grammar without
    changing vocabulary or line length, so the corpus's voice survives.

Assignment 3 used ``gpt-3.5-turbo``. This targets Claude, and the model is a
parameter, so swapping it is a one-line change.

    export ANTHROPIC_API_KEY=...
    python apps/cypher.py --theme betrayal --llm
"""

from __future__ import annotations

import os
import re
from functools import lru_cache

MODEL = "claude-opus-5"

try:  # pragma: no cover - exercised by absence, not by tests
    import anthropic

    _SDK = True
except ImportError:
    _SDK = False


def available() -> bool:
    """True when the LLM layer can actually be used.

    Checked before every call so the apps can print an honest message rather
    than failing halfway through a session.
    """
    if not _SDK:
        return False
    return bool(
        os.environ.get("ANTHROPIC_API_KEY")
        or os.environ.get("ANTHROPIC_AUTH_TOKEN")
    )


@lru_cache(maxsize=1)
def _client():
    return anthropic.Anthropic()


def _ask(prompt: str, system: str, max_tokens: int = 500) -> str:
    """One short, cheap completion. Returns '' on any failure.

    Effort is set to ``low``: both tasks here are simple lexical work, and the
    default (``high``) would spend tokens on deliberation neither needs.
    """
    try:
        response = _client().messages.create(
            model=MODEL,
            max_tokens=max_tokens,
            system=system,
            output_config={"effort": "low"},
            messages=[{"role": "user", "content": prompt}],
        )
    except Exception:
        # A co-creative session should survive a dead network. Callers treat
        # an empty string as "the enhancement is unavailable this turn".
        return ""

    return "".join(
        block.text for block in response.content if block.type == "text"
    ).strip()


def expand_theme(theme: str, n: int = 15) -> list[str]:
    """Words related to ``theme`` that a poetry corpus plausibly contains.

    Returns [] when the LLM is unavailable, which leaves the caller with the
    corpus-derived lexicon alone -- exactly the offline behaviour.
    """
    if not theme.strip() or not available():
        return []

    text = _ask(
        f"Theme: {theme}",
        system=(
            "You expand a theme into vocabulary for a poetry generator whose "
            "corpus is 20th-century poems about sadness and war. Reply with "
            f"{n} single lowercase words, comma-separated, no explanation. "
            "Prefer concrete, common words a poet would actually use over "
            "abstract or technical ones."
        ),
        max_tokens=200,
    )
    words = [w.strip().lower() for w in re.split(r"[,\n]", text)]
    return [w for w in words if w and w.isalpha()][:n]


def polish(line: str) -> str:
    """Repair a line's grammar without changing its vocabulary or length.

    Returns the line unchanged when the LLM is unavailable.
    """
    if not line.strip() or not available():
        return line

    text = _ask(
        line,
        system=(
            "You repair single lines of machine-generated verse. Fix grammar "
            "and agreement only. Do not add or remove imagery, do not change "
            "the last word, and keep the syllable count within one of the "
            "original. Reply with the corrected line and nothing else."
        ),
        max_tokens=150,
    )
    return text.splitlines()[0].strip() if text else line
