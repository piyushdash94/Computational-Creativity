"""Theme steering: rank candidate lines by closeness to a user-supplied theme.

Assignment 1 explored this idea in ``A1_cosine_similarity.py``, which scored
words by the cosine similarity of their spaCy vectors. That approach had a
quiet flaw: it loaded ``en_core_web_sm``, which ships *no* word vectors. Asking
it for ``token.vector`` returns a context-sensitive tensor, and similarities
computed from those are close to meaningless for single words -- spaCy itself
warns about this. The idea was sound; the vector source was not.

Rather than pull in a 400 MB vector model, this module learns its own
distributional semantics directly from the inspiring set: a term co-occurrence
matrix, positive pointwise mutual information, then a truncated SVD. On an
839-line corpus that trains in well under a second, needs nothing but NumPy,
and produces vectors that actually reflect *this* corpus's associations --
which is what we want, since we are steering within its vocabulary.

    >>> space = ThemeSpace.from_corpus(load_lines())
    >>> space.similarity("war", "battle")     # doctest: +SKIP
    0.71
"""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field

import numpy as np

_WORD = re.compile(r"[a-z']{2,}")

# Function words carry no thematic signal and would dominate co-occurrence.
_STOP = set("""
a an the and or but if of to in on at by for with from as is are was were be
been being am i you he she it we they me him her them my your his its our
their this that these those not no so too very can will just dont don't
""".split())


def tokenize(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if w not in _STOP]


@dataclass
class ThemeSpace:
    """Dense word vectors learned from a corpus by PPMI + SVD."""

    vocab: dict[str, int]
    vectors: np.ndarray
    counts: Counter = field(default_factory=Counter)

    # ---------------------------------------------------------------- build

    @classmethod
    def from_corpus(
        cls,
        lines: list[str],
        window: int = 4,
        dims: int = 100,
        min_count: int = 1,
    ) -> "ThemeSpace":
        """Learn vectors from ``lines``.

        ``window`` is the co-occurrence radius in words, ``dims`` the SVD rank,
        and ``min_count`` the minimum corpus frequency for a word to be kept.

        ``min_count`` defaults to 1 rather than 2 because coverage matters more
        than precision here: a user's theme word is useless to us unless it is
        in the vocabulary, and raising the threshold to 2 drops this corpus from
        1251 words to 440 and loses common themes outright ("memory" among
        them).
        """
        docs = [tokenize(line) for line in lines]
        counts = Counter(w for doc in docs for w in doc)
        vocab_words = sorted(w for w, c in counts.items() if c >= min_count)
        if not vocab_words:
            raise ValueError("corpus too small to build a theme space")
        vocab = {w: i for i, w in enumerate(vocab_words)}

        n = len(vocab)
        cooc = np.zeros((n, n), dtype=np.float64)
        for doc in docs:
            idx = [vocab[w] for w in doc if w in vocab]
            for pos, i in enumerate(idx):
                lo = max(0, pos - window)
                hi = min(len(idx), pos + window + 1)
                for j in idx[lo:pos] + idx[pos + 1:hi]:
                    cooc[i, j] += 1.0

        vectors = cls._svd(cls._ppmi(cooc), dims)
        return cls(vocab=vocab, vectors=vectors, counts=counts)

    @staticmethod
    def _ppmi(cooc: np.ndarray) -> np.ndarray:
        """Positive pointwise mutual information over a co-occurrence matrix."""
        total = cooc.sum()
        if total == 0:
            return cooc
        row = cooc.sum(axis=1, keepdims=True)
        col = cooc.sum(axis=0, keepdims=True)
        with np.errstate(divide="ignore", invalid="ignore"):
            pmi = np.log((cooc * total) / (row * col))
        return np.nan_to_num(pmi, nan=0.0, neginf=0.0, posinf=0.0).clip(min=0.0)

    @staticmethod
    def _svd(matrix: np.ndarray, dims: int) -> np.ndarray:
        u, s, _ = np.linalg.svd(matrix, full_matrices=False)
        k = min(dims, len(s))
        vecs = u[:, :k] * s[:k]
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        return vecs / np.maximum(norms, 1e-9)

    # ----------------------------------------------------------- query API

    def vector(self, word: str) -> np.ndarray | None:
        i = self.vocab.get(word.lower())
        return None if i is None else self.vectors[i]

    def similarity(self, a: str, b: str) -> float:
        va, vb = self.vector(a), self.vector(b)
        if va is None or vb is None:
            return 0.0
        return float(np.dot(va, vb))

    def neighbours(self, word: str, k: int = 12) -> list[tuple[str, float]]:
        """The ``k`` words most associated with ``word`` in this corpus."""
        v = self.vector(word)
        if v is None:
            return []
        sims = self.vectors @ v
        order = np.argsort(-sims)
        words = list(self.vocab)
        out = []
        for i in order:
            w = words[i]
            if w != word.lower():
                out.append((w, float(sims[i])))
            if len(out) >= k:
                break
        return out

    def expand(self, theme: str, k: int = 12) -> list[str]:
        """Turn a theme into a lexicon: the theme words plus their neighbours.

        Words absent from the corpus contribute nothing, which is the honest
        behaviour -- a Markov chain over this corpus cannot write about a
        subject the corpus never mentions.
        """
        seeds = [w for w in tokenize(theme) if w in self.vocab]
        lexicon: dict[str, float] = {w: 1.0 for w in seeds}
        for seed in seeds:
            for word, sim in self.neighbours(seed, k):
                if sim > 0:
                    lexicon[word] = max(lexicon.get(word, 0.0), sim)
        return sorted(lexicon, key=lambda w: -lexicon[w])

    def known(self, theme: str) -> list[str]:
        """Which words of ``theme`` the corpus actually knows."""
        return [w for w in tokenize(theme) if w in self.vocab]

    # ---------------------------------------------------------- line score

    def score(self, line: str, theme: str) -> float:
        """Mean similarity between the line's content words and the theme, 0..1.

        Returns 0.0 when the theme is entirely outside the corpus vocabulary,
        so callers can detect that case and tell the user rather than silently
        ranking at random.
        """
        seeds = [self.vector(w) for w in self.known(theme)]
        seeds = [v for v in seeds if v is not None]
        if not seeds:
            return 0.0

        theme_vec = np.mean(seeds, axis=0)
        theme_vec /= max(float(np.linalg.norm(theme_vec)), 1e-9)

        words = [self.vector(w) for w in tokenize(line)]
        words = [v for v in words if v is not None]
        if not words:
            return 0.0

        sims = [float(np.dot(v, theme_vec)) for v in words]
        # Average the top third: a line is on-theme if *some* of it lands,
        # not if every function-adjacent word does.
        sims.sort(reverse=True)
        top = sims[: max(1, len(sims) // 3)]
        return max(0.0, sum(top) / len(top))
