"""Syllable counting.

The Assignment 1 implementation had two defects that this module fixes:

1.  It returned ``count / maxsyllables`` -- a ratio -- but every caller then
    compared the result against ``maxsyllables`` itself.  With a cap of 8 the
    test ``count_syllables(line) <= 8`` was true for any line under 64
    syllables, so the constraint never actually fired.  Here we return a plain
    integer count and let the caller decide the policy.

2.  It counted syllables per *line* by summing a per-word boolean rather than
    per-word syllables, so a ten-word line scored at most 10 regardless of how
    long the words were.

Counts come from the CMU Pronouncing Dictionary when the word is known
(``pronouncing`` is a hard dependency and ships the dictionary), and fall back
to the original vowel-group heuristic otherwise -- which is what gives us
coverage of the coinages and slang a rap corpus is full of.
"""

from __future__ import annotations

import re
from functools import lru_cache

import pronouncing

_WORD = re.compile(r"[a-z']+")
_VOWELS = "aeiouy"


@lru_cache(maxsize=8192)
def syllables_in_word(word: str) -> int:
    """Syllables in a single word. CMUdict first, heuristic fallback."""
    word = word.lower().strip(".:;?!,\"()[]")
    if not word:
        return 0

    phones = pronouncing.phones_for_word(word)
    if phones:
        return pronouncing.syllable_count(phones[0])

    return _heuristic(word)


def _heuristic(word: str) -> int:
    """Vowel-group counting -- the Assignment 1 rule, corrected.

    A syllable is a vowel that is not preceded by another vowel.  Trailing
    silent 'e' is removed, unless the word ends in 'le' (``little``), and every
    word is worth at least one syllable.
    """
    count = 0
    for i, ch in enumerate(word):
        if ch in _VOWELS and (i == 0 or word[i - 1] not in _VOWELS):
            count += 1
    if word.endswith("e") and not word.endswith("le"):
        count -= 1
    return max(count, 1)


def count(line: str) -> int:
    """Total syllables in a line of verse."""
    return sum(syllables_in_word(w) for w in _WORD.findall(line.lower()))


def fits(line: str, target: int, tolerance: int = 2) -> bool:
    """True when the line lands within ``tolerance`` syllables of ``target``."""
    return abs(count(line) - target) <= tolerance


def fit_score(line: str, target: int, tolerance: int = 2) -> float:
    """Smooth 0..1 version of :func:`fits`, for weighted ranking.

    1.0 at exactly ``target``, decaying linearly to 0.0 once the line is more
    than ``2 * tolerance`` syllables away.
    """
    if target <= 0:
        return 0.0
    span = max(2 * tolerance, 1)
    return max(0.0, 1.0 - abs(count(line) - target) / span)
