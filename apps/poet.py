"""poet -- the Assignment 1 poem generator, with a scorer that works.

The original pipeline was sound in shape: generate a pool of poems, score each
one, keep the best few. What it lacked was a scorer that measured anything.
This runs the same pipeline with :mod:`cc.verse.score`, and can run the
original scorer side by side so the difference is visible rather than asserted.

    python apps/poet.py --theme war --poems 20 --keep 3
    python apps/poet.py --compare          # original vs fixed, same poems
"""

from __future__ import annotations

import argparse
import random
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cc.verse import rhyme, syllables  # noqa: E402
from cc.verse.corpus import load_lines, load_text  # noqa: E402
from cc.verse.markov import LineGenerator  # noqa: E402
from cc.verse.score import LineScorer, Weights, is_near_duplicate  # noqa: E402
from cc.verse.theme import ThemeSpace  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "poems"

MAX_SYLLABLES = 8  # the Assignment 1 cap, per the logbook


def original_score(poem: list[str]) -> float:
    """Assignment 1's ``score_poem``, reproduced faithfully.

    Kept verbatim in behaviour so the comparison in ``--compare`` is honest.
    Its three defects, in the original's own terms:

    * ``count_syllables`` returned ``count / max_syllables``, then this
      compared that ratio against ``max_syllables`` -- so the check passed for
      any line under 64 syllables and every entry in ``flags`` is 1.
    * ``rhyme_score`` compares those flags between adjacent lines, so with
      every flag at 1 it simply returns ``len(poem) - 1``. It never inspects a
      phoneme.
    * the grammar term counted a token as an error whenever its fine tag was
      not the base form of its coarse tag, penalising every plural and every
      conjugated verb. We approximate it here with a plural/past-tense count,
      which reproduces its behaviour without requiring spaCy.

    The upshot is sharper than "it scores badly". Because every line passes the
    syllable check, ``sum(flags)`` is always exactly ``len(poem)`` and
    ``rhyme_score`` is always exactly ``len(poem) - 1``. Both are constants.
    The *only* term that varies between poems is the error count -- so the
    scorer that advertised itself as measuring syllables, rhyme and grammar was
    in fact ranking poems by one thing: how few inflected words they contain.

    ``--compare`` prints the per-term table that demonstrates this.
    """
    flags = []
    for line in poem:
        ratio = syllables.count(line) / MAX_SYLLABLES
        flags.append(1 if ratio <= MAX_SYLLABLES else 0)

    rhyme_score = sum(
        1 for i in range(len(poem) - 1) if flags[i] == flags[i + 1]
    )

    grammatical_errors = 0
    for line in poem:
        for word in line.lower().split():
            if word.endswith("s") or word.endswith("ed"):
                grammatical_errors += 1

    total = sum(flags) + rhyme_score - grammatical_errors
    return total / max(len(poem), 1)


class Poet:
    """Generates and ranks whole poems."""

    def __init__(self, theme: str = "", lines: int = 10,
                 syllable_target: int = MAX_SYLLABLES, seed: int | None = None):
        if seed is not None:
            random.seed(seed)
        self.space = ThemeSpace.from_corpus(load_lines())
        self.generator = LineGenerator(load_text())
        self.scorer = LineScorer(self.space, Weights())
        self.theme = theme
        self.lines = lines
        self.syllable_target = syllable_target

    def poem(self) -> list[str]:
        """One poem: lines chosen greedily, each rhyming with the one before."""
        chosen: list[str] = []
        endings: set[str] = set()
        prev_end = ""

        while len(chosen) < self.lines:
            pool = [
                c for c in self.generator.candidates(
                    150, max_words=self.syllable_target + 4)
                if c not in chosen and not is_near_duplicate(c, chosen)
            ]
            if not pool:
                break
            best = self.scorer.best(
                pool,
                theme=self.theme,
                rhyme_with=prev_end,
                syllable_target=self.syllable_target,
                used_endings=endings,
            )
            if best is None:
                break
            chosen.append(best.line)
            endings.add(rhyme.last_word(best.line))
            prev_end = rhyme.last_word(best.line)
        return chosen

    def score(self, poem: list[str]) -> float:
        """Mean fixed-scorer score across the poem's lines."""
        if not poem:
            return 0.0
        total = 0.0
        prev_end = ""
        for line in poem:
            total += self.scorer.score(
                line,
                theme=self.theme,
                rhyme_with=prev_end,
                syllable_target=self.syllable_target,
            ).total
            prev_end = rhyme.last_word(line)
        return total / len(poem)

    def generate_and_rank(self, n: int, keep: int) -> list[tuple[list[str], float]]:
        poems = [self.poem() for _ in range(n)]
        scored = [(p, self.score(p)) for p in poems if p]
        scored.sort(key=lambda x: -x[1])
        return scored[:keep]


def save(poem: list[str], theme: str, score: float, index: int) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    slug = (theme or "poem").replace(" ", "-")[:24]
    path = OUT / f"poet-{slug}-{stamp}-{index}.txt"
    path.write_text(
        f"# theme: {theme}\n# score: {score:.3f}\n\n" + "\n".join(poem) + "\n",
        encoding="utf-8",
    )
    return path


def _original_terms(poem: list[str]) -> tuple[int, int, int]:
    """The three terms of the original scorer, separately."""
    flags = [1 if syllables.count(l) / MAX_SYLLABLES <= MAX_SYLLABLES else 0
             for l in poem]
    rhyme_term = sum(1 for i in range(len(poem) - 1) if flags[i] == flags[i + 1])
    errors = sum(1 for l in poem for w in l.lower().split()
                 if w.endswith("s") or w.endswith("ed"))
    return sum(flags), rhyme_term, errors


def run_compare(poet: Poet, n: int) -> None:
    """Rank the same poems both ways and report how much the order changes."""
    poems = [p for p in (poet.poem() for _ in range(n)) if p]
    fixed = sorted(poems, key=poet.score, reverse=True)
    orig = sorted(poems, key=original_score, reverse=True)

    orig_scores = [original_score(p) for p in poems]
    fixed_scores = [poet.score(p) for p in poems]

    print(f"generated {len(poems)} poems on theme '{poet.theme or '(none)'}'\n")
    print("original scorer:")
    print(f"    range {min(orig_scores):+.3f} .. {max(orig_scores):+.3f}"
          f"   spread {max(orig_scores) - min(orig_scores):.3f}")
    print("fixed scorer:")
    print(f"    range {min(fixed_scores):+.3f} .. {max(fixed_scores):+.3f}"
          f"   spread {max(fixed_scores) - min(fixed_scores):.3f}")

    agree = sum(1 for a, b in zip(fixed, orig) if a is b)
    print(f"\nrank agreement on {len(poems)} poems: {agree}/{len(poems)} positions identical")

    print("\noriginal scorer, term by term:")
    print(f"    {'syllables':>10} {'rhyme':>7} {'errors':>7} {'total':>8}")
    for p in poems:
        syl, rh, err = _original_terms(p)
        print(f"    {syl:>10} {rh:>7} {err:>7} {original_score(p):>8.3f}")

    syls = {_original_terms(p)[0] for p in poems}
    rhs = {_original_terms(p)[1] for p in poems}
    if len(syls) == 1 and len(rhs) == 1:
        print(f"\n    The syllable term is {syls.pop()} for every poem, and the "
              f"rhyme term is {rhs.pop()} for every poem.")
        print("    Only the error count varies, so those two terms contribute")
        print("    nothing at all to the ranking. The scorer that advertised")
        print("    syllables, rhyme and grammar is a plural-and-past-tense")
        print("    penalty wearing the name of a poetry metric.")

    print("\n--- best poem by the FIXED scorer ---")
    print("\n".join(fixed[0]))
    print("\n--- best poem by the ORIGINAL scorer ---")
    print("\n".join(orig[0]))


def main() -> None:
    ap = argparse.ArgumentParser(description="Assignment 1 poem generator, rescored.")
    ap.add_argument("--theme", default="", help="steer the poem toward a theme")
    ap.add_argument("--lines", type=int, default=10, help="lines per poem")
    ap.add_argument("--syllables", type=int, default=MAX_SYLLABLES, help="target line length")
    ap.add_argument("--poems", type=int, default=10, help="how many poems to generate")
    ap.add_argument("--keep", type=int, default=3, help="how many to keep")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--compare", action="store_true",
                    help="rank the same poems with the original and fixed scorers")
    ap.add_argument("--save", action="store_true", help="write the kept poems to outputs/poems/")
    args = ap.parse_args()

    poet = Poet(theme=args.theme, lines=args.lines,
                syllable_target=args.syllables, seed=args.seed)

    if args.compare:
        run_compare(poet, args.poems)
        return

    for i, (poem, score) in enumerate(poet.generate_and_rank(args.poems, args.keep), 1):
        print(f"--- poem {i}   score {score:.3f} ---")
        print("\n".join(poem))
        if args.save:
            print(f"    saved -> {save(poem, args.theme, score, i)}")
        print()


if __name__ == "__main__":
    main()
