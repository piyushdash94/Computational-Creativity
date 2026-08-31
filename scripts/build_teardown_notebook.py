"""Generate notebooks/01-scorer-teardown.ipynb.

The notebook is built from this script rather than hand-edited so it can be
regenerated after the engine changes. Run it, then execute the notebook:

    python scripts/build_teardown_notebook.py
    jupyter nbconvert --execute --inplace notebooks/01-scorer-teardown.ipynb
"""

from __future__ import annotations

from pathlib import Path

import nbformat as nbf

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "notebooks" / "01-scorer-teardown.ipynb"


def md(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_markdown_cell(text.strip())


def code(text: str) -> nbf.NotebookNode:
    return nbf.v4.new_code_cell(text.strip())


CELLS = [
    md("""
# What the scorer was actually measuring

Assignment 1 generated ten poems, scored each one, and kept the best three.
The scoring function summed three terms — syllables, rhyme, grammar — and the
logbook describes each of them:

> - **Syllable Count (0-1):** Each line's syllable count in the generated poem is assessed. If it meets the limit, it receives a score of 1; otherwise, it gets 0.
> - **Rhyme Scheme (0-1):** It assesses matching syllable counts between lines. A match receives 1 point; otherwise, it gets 0.
> - **Grammatical Errors (Penalty):** Errors are identified and reduce the score.

This notebook takes those three terms apart and measures each one. The
conclusion is not that the scorer scored badly — it is that **two of its three
terms are mathematically constant**, and the third measures something nobody
intended.

Everything here runs offline.
"""),
    code("""
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd().parent / "src"))
sys.path.insert(0, str(Path.cwd().parent / "apps"))

import matplotlib.pyplot as plt
import numpy as np

from cc.verse import rhyme, syllables
from cc.verse.corpus import load_lines, load_text
from cc.verse.markov import LineGenerator
from cc.verse.score import LineScorer, Weights
from cc.verse.theme import ThemeSpace

plt.rcParams.update({"figure.dpi": 110, "font.size": 10, "axes.grid": True,
                     "grid.alpha": 0.3, "axes.spines.top": False,
                     "axes.spines.right": False})

lines = load_lines()
print(f"inspiring set: {len(lines)} non-empty lines, theme 'Sadness and War'")
"""),
    md("""
## 1. The syllable term

The original counted syllables like this:

```python
def count_syllables(line):
    vowels = 'aeiouy'
    line = line.lower().strip(".:;?!")
    count = sum(1 for word in line.split() if word and (...))
    return count / max_syllables          # <- a ratio
```

and then every caller tested it against the cap itself:

```python
if line and count_syllables(line) <= max_syllables:   # ratio <= 8
```

With `max_syllables = 8`, the test `count/8 <= 8` only fails once a line
exceeds **64** syllables. Let's see how often that happens.
"""),
    code("""
MAX_SYLLABLES = 8

generator = LineGenerator(load_text())
candidates = generator.candidates(300)

counts = np.array([syllables.count(c) for c in candidates])
original_check = (counts / MAX_SYLLABLES) <= MAX_SYLLABLES   # what the code did
intended_check = counts <= MAX_SYLLABLES                     # what it meant

print(f"{len(candidates)} candidate lines")
print(f"  longest line:                      {counts.max()} syllables")
print(f"  pass the ORIGINAL check:  {original_check.sum():>4} / {len(candidates)}"
      f"  ({100 * original_check.mean():.1f}%)")
print(f"  pass the INTENDED check:  {intended_check.sum():>4} / {len(candidates)}"
      f"  ({100 * intended_check.mean():.1f}%)")
"""),
    code("""
fig, ax = plt.subplots(figsize=(8, 3.6))
ax.hist(counts, bins=range(0, counts.max() + 3), color="#b0b7c3", edgecolor="white")
ax.axvline(MAX_SYLLABLES, color="#c1440e", lw=2,
           label=f"intended cap ({MAX_SYLLABLES} syllables)")
ax.axvline(MAX_SYLLABLES ** 2, color="#1f6f8b", lw=2, ls="--",
           label=f"cap the code actually applied ({MAX_SYLLABLES**2})")
ax.set_xlabel("syllables in line")
ax.set_ylabel("lines")
ax.set_title("The syllable filter never fired")
ax.legend()
plt.tight_layout()
plt.show()
"""),
    md("""
The intended cap would have rejected most generated lines. The cap that was
actually applied sits off the right-hand edge of the distribution, so the
filter passed everything.

That matters beyond the filter itself, because the score's first term is the
**sum of those pass/fail flags** — and if every flag is 1, the term is just
`len(poem)` for every poem. A constant.
"""),
    md("""
## 2. The rhyme term

```python
rhyme_score = 0
for i in range(len(poem.split("\\n")) - 1):
    if syllables[i] == syllables[i + 1]:
        rhyme_score += 1
```

`syllables` here is the list of pass/fail flags from term 1 — not syllable
counts, and certainly not phonemes. Since every flag is 1, every adjacent pair
matches, and the term is always `len(poem) - 1`.

So the rhyme term never inspects a word. Let's confirm on real poems, and then
measure what the rhyme *actually* was.
"""),
    code("""
def original_terms(poem):
    \"\"\"The three terms of the original scorer, computed separately.\"\"\"
    flags = [1 if syllables.count(l) / MAX_SYLLABLES <= MAX_SYLLABLES else 0
             for l in poem]
    rhyme_term = sum(1 for i in range(len(poem) - 1) if flags[i] == flags[i + 1])
    errors = sum(1 for l in poem for w in l.lower().split()
                 if w.endswith("s") or w.endswith("ed"))
    return sum(flags), rhyme_term, errors


POEM_LINES = 8
poems = [candidates[i:i + POEM_LINES]
         for i in range(0, len(candidates) - POEM_LINES, POEM_LINES)][:24]

terms = np.array([original_terms(p) for p in poems])
print(f"{len(poems)} poems of {POEM_LINES} lines\\n")
print(f"  syllable term : {sorted({int(v) for v in terms[:, 0]})}   <- distinct values")
print(f"  rhyme term    : {sorted({int(v) for v in terms[:, 1]})}   <- distinct values")
print(f"  error term    : {sorted({int(v) for v in terms[:, 2]})}")
"""),
    code("""
fig, ax = plt.subplots(figsize=(9, 3.8))
x = np.arange(len(poems))
ax.bar(x, terms[:, 0], color="#7a9e9f", label="syllable term (constant)")
ax.bar(x, terms[:, 1], bottom=terms[:, 0], color="#b8b8d1",
       label="rhyme term (constant)")
ax.bar(x, -terms[:, 2], color="#c1440e", label="error term (the only variable)")
ax.axhline(0, color="black", lw=0.8)
ax.set_xlabel("poem")
ax.set_ylabel("contribution to score")
ax.set_title("Two of three terms are flat across every poem")
ax.legend(loc="lower left", fontsize=9)
plt.tight_layout()
plt.show()
"""),
    md("""
The two blocks above the line are identical for every poem. Only the red bar
below it moves — so the ranking was produced **entirely** by the error term.

And the error term counted a token as ungrammatical whenever its fine-grained
POS tag was not the base form of its coarse tag, which penalises every plural
noun and every conjugated verb. The scorer that advertised syllables, rhyme and
grammar ranked poems by *how few inflected words they contained*.
"""),
    md("""
## 3. What rhyme looks like when you measure it

`cc.verse.rhyme` compares CMU Pronouncing Dictionary phonemes from the last
stressed vowel onward — the standard definition of a perfect rhyme — with a
slant-rhyme tier that agrees on the vowel nucleus and coda.
"""),
    code("""
pairs = [("night", "fight"), ("mind", "find"), ("war", "more"),
         ("sorrow", "tomorrow"), ("will", "illegal"), ("pain", "again"),
         ("night", "night")]

print(f"{'word A':<12}{'word B':<12}{'rhyme part A':<16}{'rhyme part B':<16}score")
print("-" * 62)
for a, b in pairs:
    print(f"{a:<12}{b:<12}{rhyme.rhyme_part(a):<16}{rhyme.rhyme_part(b):<16}"
          f"{rhyme.score(a, b):.1f}")
"""),
    md("""
`will` / `illegal` is the case that shaped the implementation. An earlier
version compared only the final phoneme, and since both end in `L` it called
them a rhyme. Requiring the **vowel nucleus** to agree as well fixes it, while
`sorrow` / `tomorrow` still registers as a slant rhyme — CMUdict marks their
stress inconsistently, so a strict equality test would miss a rhyme any
listener hears.

Now: how often did the original generator's poems actually rhyme?
"""),
    code("""
def measured_rhyme_rate(poem):
    \"\"\"Fraction of adjacent line pairs that genuinely rhyme.\"\"\"
    if len(poem) < 2:
        return 0.0
    hits = sum(rhyme.score(poem[i + 1], rhyme.last_word(poem[i])) > 0
               for i in range(len(poem) - 1))
    return hits / (len(poem) - 1)


claimed = terms[:, 1] / (POEM_LINES - 1)          # what the original reported
measured = np.array([measured_rhyme_rate(p) for p in poems])

fig, ax = plt.subplots(figsize=(8, 3.6))
ax.plot(claimed, "o-", color="#b8b8d1", label="original 'rhyme scheme' term")
ax.plot(measured, "o-", color="#c1440e", label="rhyme actually present")
ax.set_ylim(-0.05, 1.15)
ax.set_xlabel("poem")
ax.set_ylabel("fraction of adjacent lines rhyming")
ax.set_title("Claimed rhyme vs. measured rhyme")
ax.legend()
plt.tight_layout()
plt.show()

print(f"original term reports  : {claimed.mean():.0%} of line pairs rhyming")
print(f"phonemes actually agree: {measured.mean():.0%} of line pairs")
"""),
    md("""
The original reports a perfect rhyme scheme for every poem. The real rate is a
fraction of that.

This is the number behind the Assignment 3 survey result. All three rappers
interviewed rated rhyme the weakest property of the generated verse — 5/10,
5/10 and 6/10 — and asked for it to be improved. They were reading output from
a system whose objective function had never contained a rhyme term at all.
"""),
    md("""
## 4. Ranking with a scorer that works

Same generator, same corpus, same poems. Only the objective changes: theme
similarity from corpus-trained vectors, phonetic rhyme, syllable distance from
a target, and a freshness penalty on repeated end-words.
"""),
    code("""
space = ThemeSpace.from_corpus(lines)
scorer = LineScorer(space, Weights())

def original_score(poem):
    syl, rh, err = original_terms(poem)
    return (syl + rh - err) / len(poem)

def fixed_score(poem, theme="war"):
    total, previous = 0.0, ""
    for line in poem:
        total += scorer.score(line, theme=theme, rhyme_with=previous,
                              syllable_target=MAX_SYLLABLES).total
        previous = rhyme.last_word(line)
    return total / len(poem)

original_scores = np.array([original_score(p) for p in poems])
fixed_scores = np.array([fixed_score(p) for p in poems])

order_original = np.argsort(-original_scores)
order_fixed = np.argsort(-fixed_scores)
agreement = np.mean(order_original == order_fixed)
print(f"rank agreement between the two scorers: {agreement:.0%}")
"""),
    code("""
fig, axes = plt.subplots(1, 2, figsize=(11, 3.9))

axes[0].scatter(original_scores, fixed_scores, s=45, color="#1f6f8b", alpha=0.8)
axes[0].set_xlabel("original score")
axes[0].set_ylabel("fixed score")
axes[0].set_title("The two scorers disagree")
correlation = np.corrcoef(original_scores, fixed_scores)[0, 1]
axes[0].annotate(f"r = {correlation:.2f}", xy=(0.05, 0.9),
                 xycoords="axes fraction", fontsize=11)

ranks = np.empty_like(order_fixed)
ranks[order_fixed] = np.arange(len(poems))
original_ranks = np.empty_like(order_original)
original_ranks[order_original] = np.arange(len(poems))
for i in range(len(poems)):
    axes[1].plot([0, 1], [original_ranks[i], ranks[i]], "-o", ms=4,
                 color="#c1440e", alpha=0.6)
axes[1].set_xticks([0, 1])
axes[1].set_xticklabels(["original rank", "fixed rank"])
axes[1].set_ylabel("position (0 = best)")
axes[1].invert_yaxis()
axes[1].set_title("Where each poem moves")

plt.tight_layout()
plt.show()
"""),
    md("""
The two orderings are close to unrelated. That is the practical cost of the
defect: Assignment 1 selected its "best three" poems out of ten using this
ordering, so the poems that were submitted were chosen by a measurement that
was not measuring poetry.
"""),
    md("""
## 5. The same mistake in Assignment 2

The recipe generator's logbook states the objective plainly — evolve a recipe
that *"maximized the incorporation of diverse ingredients"*. The fitness
function was `return len(included_ingredients)`, and `geneticalgorithm`
**minimises**.
"""),
    code("""
from cc.recipes.ga import compare, load_recipes

recipes = load_recipes()
total = len({i.key for r in recipes for i in r.ingredients})
result = compare(recipes)

print(f"distinct ingredients available: {total}")
print(f"  as submitted   -> {result['original']['count']:>2} ingredients")
print(f"  sign corrected -> {result['fixed']['count']:>2} ingredients")
"""),
    code("""
fig, ax = plt.subplots(figsize=(8, 3.8))
original_curve = np.abs(result["original"]["curve"])
fixed_curve = np.abs(result["fixed"]["curve"])
ax.plot(original_curve, lw=2, color="#c1440e", label="as submitted (minimises)")
ax.plot(fixed_curve, lw=2, color="#1f6f8b", label="sign corrected (maximises)")
ax.axhline(total, color="grey", ls=":", label=f"all {total} ingredients")
ax.set_xlabel("generation")
ax.set_ylabel("distinct ingredients in best recipe")
ax.set_ylim(0, total + 3)
ax.set_title("The objective was pointing the wrong way")
ax.legend()
plt.tight_layout()
plt.show()
"""),
    md("""
The submitted version converges on `[1, 1, 1]` — the same recipe selected three
times, giving the fewest possible distinct ingredients. The corrected version
reaches `[0, 1, 2]` and collects all of them.

The report reads its own descending curve as progress: *"a drop in the
objective function indicates that the algorithm is getting closer to its ideal
answer."* The descent is real; what it measures is diversity being destroyed.
The report even notes the symptom two paragraphs later — *"we keep facing the
issue of ingredients repeating themselves … it is either flour or butter"* —
which is exactly what collapsing onto a single recipe produces.
"""),
    md("""
## What this cost, and what it's worth

Both systems generated fine. Both were evaluated by functions that returned
plausible numbers and produced plausible-looking plots, and in both cases the
number was disconnected from the thing it was named after.

Nothing in either failure was exotic:

- a function returning a **ratio** where its caller expected a **count**
- an objective with the **wrong sign** for its optimiser's convention
- a variable reused across two loops so a rhyme check read **syllable flags**

Each is a few characters. Each silently inverted or erased an entire
experiment, and the output stayed convincing enough that nobody looked. The
corrected engine is in [`src/cc/verse/`](../src/cc/verse); the originals are
kept in [`reference/originals/`](../reference/originals) so every claim in this
notebook can be checked against the code it describes.
"""),
]


def main() -> None:
    notebook = nbf.v4.new_notebook(cells=CELLS)
    notebook.metadata = {
        "kernelspec": {"display_name": "Python 3", "language": "python",
                       "name": "python3"},
        "language_info": {"name": "python"},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    nbf.write(notebook, str(OUT))
    print(f"wrote {OUT} ({len(CELLS)} cells)")


if __name__ == "__main__":
    main()
