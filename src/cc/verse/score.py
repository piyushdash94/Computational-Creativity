"""Composite line scoring -- the replacement for Assignment 1's ``score_poem``.

The original combined three terms::

    total_score = sum(syllables) + rhyme_score - grammatical_errors

Every one of them was broken:

* ``syllables`` compared a *ratio* against a syllable cap, so the test passed
  for essentially any line and the term was near-constant.
* ``rhyme_score`` compared adjacent lines' syllable flags. It never looked at
  a phoneme.
* ``grammatical_errors`` counted a token as an error whenever its fine-grained
  tag was not the base form of its coarse tag -- so every plural noun and every
  conjugated verb was penalised. It measured inflection, not grammar.

The result was a selector that ranked poems by noise. This module keeps the
same *shape* -- a weighted sum of interpretable terms -- but each term now
measures what its name claims, and each is normalised to 0..1 so the weights
mean something.
"""

from __future__ import annotations

from dataclasses import dataclass

from . import rhyme, syllables
from .theme import ThemeSpace, tokenize


def longest_shared_run(a: str, b: str) -> int:
    """Length, in words, of the longest run of words the two lines share.

    A Markov chain over a small corpus keeps re-walking the same high-traffic
    paths, so it emits lines that differ by a word or two:

        "Blue for the day and the terror of the lawn party"
        "Black for the day and the terror of the battles"

    Those are not verbatim duplicates, so an exact-match filter misses them --
    and a Jaccard overlap of *content* words misses them too, scoring only
    0.29, because the shared material ("for the day and the terror of the") is
    almost entirely function words that content-word tokenising strips out.
    What a listener actually hears is the shared eight-word run, so that is
    what we measure.
    """
    wa = a.lower().split()
    wb = b.lower().split()
    if not wa or not wb:
        return 0
    # Classic dynamic-programming longest common substring, over words.
    best = 0
    prev = [0] * (len(wb) + 1)
    for i in range(1, len(wa) + 1):
        cur = [0] * (len(wb) + 1)
        for j in range(1, len(wb) + 1):
            if wa[i - 1] == wb[j - 1]:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


def is_near_duplicate(line: str, seen: list[str], max_run: int = 4) -> bool:
    """True when ``line`` shares a run of more than ``max_run`` words with any
    line already used."""
    return any(longest_shared_run(line, prev) > max_run for prev in seen)


@dataclass
class Weights:
    """Relative importance of each term. Need not sum to 1."""

    theme: float = 1.0
    rhyme: float = 1.0
    meter: float = 0.6
    freshness: float = 0.4


@dataclass
class Scored:
    line: str
    total: float
    parts: dict[str, float]

    def explain(self) -> str:
        bits = "  ".join(f"{k}={v:.2f}" for k, v in self.parts.items())
        return f"{self.total:.3f}  [{bits}]  {self.line}"


class LineScorer:
    """Ranks candidate lines against a theme, a rhyme target and a meter."""

    def __init__(self, space: ThemeSpace, weights: Weights | None = None) -> None:
        self.space = space
        self.weights = weights or Weights()

    def score(
        self,
        line: str,
        theme: str = "",
        rhyme_with: str = "",
        syllable_target: int = 0,
        used_endings: set[str] | None = None,
    ) -> Scored:
        """Score one line. Terms with no target supplied are skipped entirely."""
        w = self.weights
        parts: dict[str, float] = {}
        total = 0.0
        weight_sum = 0.0

        if theme:
            parts["theme"] = self.space.score(line, theme)
            total += w.theme * parts["theme"]
            weight_sum += w.theme

        if rhyme_with:
            parts["rhyme"] = rhyme.score(line, rhyme_with)
            total += w.rhyme * parts["rhyme"]
            weight_sum += w.rhyme

        if syllable_target:
            parts["meter"] = syllables.fit_score(line, syllable_target)
            total += w.meter * parts["meter"]
            weight_sum += w.meter

        # Freshness penalises reusing an end-word already heard in this verse.
        # Assignment 1 handled this with a hard cap (`last_words.count(w) < 3`);
        # as a soft term it can be traded off against a strong rhyme instead.
        if used_endings is not None:
            fresh = 0.0 if rhyme.last_word(line) in used_endings else 1.0
            parts["fresh"] = fresh
            total += w.freshness * fresh
            weight_sum += w.freshness

        return Scored(line=line, total=total / max(weight_sum, 1e-9), parts=parts)

    def rank(self, candidates: list[str], **kwargs) -> list[Scored]:
        """All candidates, best first."""
        return sorted(
            (self.score(c, **kwargs) for c in candidates),
            key=lambda s: -s.total,
        )

    def best(self, candidates: list[str], **kwargs) -> Scored | None:
        ranked = self.rank(candidates, **kwargs)
        return ranked[0] if ranked else None
