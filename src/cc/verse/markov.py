"""The Markov line generator.

This is Assignment 1's generator, unchanged in principle: a ``markovify``
model over the inspiring set, read line-by-line so that a "sentence" is a line
of verse. What changes is everything downstream -- the candidates it produces
are now ranked by :mod:`cc.verse.score` instead of being accepted on a
syllable test that never fired.

The variables in the original were named ``bars`` and ``last_words`` because
the whole lineage descends from a rap-lyric generator. Assignment 3 brought it
back to rap; the naming was prophetic.
"""

from __future__ import annotations

import markovify

from . import corpus


class LineGenerator:
    """Generates candidate lines of verse from a corpus."""

    def __init__(
        self,
        text: str | None = None,
        state_size: int = 2,
        max_overlap_ratio: float = 0.5,
        tries: int = 100,
    ) -> None:
        self.model = markovify.NewlineText(text or corpus.load_text(), state_size=state_size)
        self.max_overlap_ratio = max_overlap_ratio
        self.tries = tries

    def line(self, max_words: int | None = None) -> str | None:
        """One candidate line, or None if the model could not make one."""
        return self.model.make_sentence(
            max_overlap_ratio=self.max_overlap_ratio,
            tries=self.tries,
            max_words=max_words,
        )

    def candidates(self, n: int = 200, max_words: int | None = None) -> list[str]:
        """``n`` distinct candidate lines.

        Overgenerating and then filtering is the core move: Assignment 1 kept
        the *first* line that passed a threshold, so the constraint could only
        ever reject, never prefer. Ranking a pool lets the constraints choose.

        ``max_words`` caps how far the chain may wander before it must land on
        a line ending. Without it a chain over short bars will happily splice
        four of them together -- the model has no notion of a bar, only of
        states -- and a thirty-word "bar" wastes a slot in the pool no matter
        how badly the meter term scores it.
        """
        seen: set[str] = set()
        for _ in range(n * 3):
            line = self.line(max_words=max_words)
            if line and line not in seen:
                seen.add(line)
            if len(seen) >= n:
                break
        return list(seen)
