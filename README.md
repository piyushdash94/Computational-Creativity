# Computational Creativity

Four generative systems built for the Computational Creativity course at
Leiden (2023–24), rebuilt as working software.

The generators always worked. **The evaluation functions didn't** — and because
their output looked plausible, nobody noticed. This repository fixes them and
shows the difference, with the original code kept alongside so every claim can
be checked.

```bash
pip install -e .
python apps/cypher.py --theme war        # co-creative rap, offline
python apps/poet.py --compare            # the broken scorer vs the fixed one
```

The full teardown, with plots, is in
**[`notebooks/01-scorer-teardown.ipynb`](notebooks/01-scorer-teardown.ipynb)** —
it renders on GitHub without running anything.

---

## The finding

### The poem scorer measured nothing it claimed to

Assignment 1 generated ten poems, scored them, and kept the best three. The
scorer summed three terms — syllables, rhyme, grammar. Run `--compare` and it
prints this:

```
original scorer, term by term:
     syllables   rhyme  errors    total
             6       5       9    0.333
             6       5       4    1.167
             6       5       7    0.667
             6       5       4    1.167
             6       5      10    0.167
             6       5       7    0.667

    The syllable term is 6 for every poem, and the rhyme term is 5 for every poem.
```

Both constant, for a mechanical reason. `count_syllables` returned
`count / max_syllables` — a *ratio* — and the caller compared it against
`max_syllables` itself, so the check passed for any line under 64 syllables and
every flag was 1. The rhyme term then compared those flags between adjacent
lines, so it was always `len(poem) - 1`. It never looked at a phoneme.

That leaves the grammar term as the only thing that varied. It counted a token
as an error whenever its fine-grained POS tag wasn't the base form of its coarse
tag — penalising every plural noun and every conjugated verb.

**The scorer that advertised syllables, rhyme and grammar was ranking poems by
how few inflected words they contained.**

All three rappers we later surveyed for Assignment 3 independently rated rhyme
the weakest property of the output (5/10, 5/10, 6/10). They were right, and the
reason was that rhyme was never in the objective.

### The recipe GA maximised the opposite of its goal

Assignment 2's logbook states the aim: evolve a recipe that *"maximized the
incorporation of diverse ingredients"*. The fitness function was:

```python
return len(included_ingredients)
```

`geneticalgorithm` **minimises**. So 100 generations searched for the composite
recipe with the *fewest* distinct ingredients. Running both signs on the same
data:

| Objective | Converges to | Composite recipe |
|---|---|---|
| As submitted | `[1, 1, 1]` | **8** of 24 ingredients — the same recipe three times |
| Sign corrected | `[0, 1, 2]` | **24** of 24 ingredients — all three recipes |

The report reads its descending convergence plot as progress — *"a drop in the
objective function indicates that the algorithm is getting closer to its ideal
answer"* — but the descent *is* diversity being destroyed. The report even
records the symptom without connecting it: *"we keep facing the issue of
ingredients repeating themselves … it is either flour or butter."* That is what
collapsing onto one recipe looks like.

One character: `return -len(included_ingredients)`.

---

## The systems

### 1. `apps/poet.py` — poem generator (Assignment 1)

Markov chain over the inspiring set, lines ranked by a scorer that measures
what it says. Same pipeline as the original; different objective.

```bash
python apps/poet.py --theme war --lines 8 --poems 20 --keep 3
python apps/poet.py --compare        # ranks the same poems both ways
```

### 2. `apps/cypher.py` — co-creative rap (Assignment 3)

You give a theme and write a bar; it offers three that rhyme with your last
word, land on your syllable count, and sit close to your theme. You pick one or
overrule it — **and which one you pick changes how it ranks the next bar.**

**Runs fully offline** — no API key, no model download, no network.

```bash
python apps/cypher.py --styles                        # list inspiring sets
python apps/cypher.py --style drill --theme cold
python apps/cypher.py --style storytelling --syllables 14
```

**Four inspiring sets**, discovered from `data/corpus/styles/` — drop a `.txt`
in and it appears, no code change. The three rap sets are **original writing**
(published lyrics are copyrighted); they're seeds meant to be expanded, and
[`styles/README.md`](data/corpus/styles/README.md) explains how. The styles are
the three the survey covered, and they produce genuinely different vocabulary:

```
drill         cold   ->  colder, stairwell, flat, jacket, year
storytelling  mother ->  coins, row, cry, camera, wash
mumble        money  ->  sleeping, while, loved, mind, fell
```

**The feedback loop is real.** The report promised an "adaptive feedback
mechanism [that] helps fine-tune subsequent outputs"; the first version here
didn't have one — picking a suggestion chose a line and changed nothing else.
Now each choice is a labelled preference over the scorer's terms, and the
weights move by a perceptron-style update:

```
w  <-  w + lr * (chosen_term - mean(rejected_term))
```

```
    learned from 6 choices:
      theme      1.05 ^  #############
      rhyme      1.35 ^  ################
      meter      0.42 v  #####
      freshness  0.40    #####
    leading preference: rhyme
```

Ask for `/weights` mid-session to see it. A term that carries no signal — every
option scoring the same on meter — correctly doesn't move.

```
[theme: sadness  meter: 12 syllables]
you | the day and the terror of the marshes and planes
 me | its arms turning like a cat with a brother's tears,
you | i feel like you're in a prison in the bathroom,
 me | The memories of the old memorial days.
```

Assignment 3 was built by making the Assignment 1 generator interactive, and
the repo is arranged the same way: `poet` and `cypher` are two front-ends over
one engine in `src/cc/verse/`. The lineage runs deeper than that — the
Assignment 1 code names its variables `bars` and `last_words` because it was
adapted from a rap-lyric generator. Assignment 3 brought it home.

### 3. `src/cc/recipes/ga.py` — recipe generator (Assignment 2)

Genetic algorithm composing cookie recipes, with the objective the right way up.

```python
from cc.recipes.ga import compare
compare()["fixed"]["count"]     # 24
compare()["original"]["count"]  # 8
```

### 4. `apps/midi.py` — MIDI tokenisation

The original round-trip kept pitch and discarded everything else, giving every
note a fixed velocity of 64 and a fixed duration of 480 ticks:

| | original file | old round-trip | now |
|---|---|---|---|
| duration | 92.2 s | **608.5 s** | 92.2 s |
| tracks | 4 | 1 | 4 |
| ticks/beat | 192 | 480 | 192 |
| velocities | 96, 127 | 64 | 96, 127 |
| tempo, time signature | present | dropped | preserved |

All 1217 notes now survive identically in pitch, velocity, duration and onset
spacing. `generate_continuations` — which returned sliding windows of its own
input, so it could only echo — is replaced by a real Markov chain over
quantised notes.

```bash
python apps/midi.py roundtrip data/midi_still_dre.mid
python apps/midi.py continue  data/midi_still_dre.mid --length 64
```

It reports its own novelty, and the honest answer is low: the single MIDI file
here is a looped riff with **4 distinct pitches**, so only three states in the
whole piece have more than one possible successor. The chain has almost nothing
to choose between. That is the training data, not the model — and saying so is
cheaper than a plot that implies otherwise.

---

## How the engine works

```
                    your theme + your last bar
                              │
    ┌──────────────┐          ▼
    │  poemsCC.txt │──▶ markov.py ──▶ 250 candidate lines
    └──────┬───────┘                        │
           │                                ▼
           └──▶ theme.py ──────────▶ ┌─────────────┐
                (PPMI + SVD)         │  score.py   │──▶ best bar
                                     └─────────────┘
                 rhyme.py ─────────────────▲  │
                 (CMUdict phonemes)        │  │
                 syllables.py ─────────────┘  │
                 (CMUdict counts)             │
                                              ▼
                                        near-duplicate filter
```

**Overgenerate, then rank.** The original accepted the *first* line past a
threshold, so its constraints could only reject, never prefer. Scoring a pool
of 250 lets them choose.

| Module | Does | Why it's not off-the-shelf |
|---|---|---|
| `syllables.py` | CMUdict counts, heuristic fallback | Returns a count, not a ratio. Fallback covers slang CMUdict lacks. |
| `rhyme.py` | Perfect and slant rhyme from phonemes | Slant rhyme compares the vowel nucleus *and* coda — comparing only the last phoneme rhymed "will" with "illegal". |
| `theme.py` | Word vectors trained on the corpus | Assignment 1 used `en_core_web_sm`, which ships **no word vectors**; its similarities were near-meaningless. Rather than a 400 MB model, this learns PPMI+SVD vectors from the 839-line corpus in 0.09 s. |
| `score.py` | Weighted sum of normalised terms | Same shape as the original. Every term now measures its name. |
| `preference.py` | Learns the weights from your choices | The report's "adaptive feedback mechanism", which never existed in code. |

`theme.py` will tell you when it can't help:

```
NOTE: none of 'betrayal' appears in the inspiring set, so theme steering is off.
The corpus is 'Sadness and War' -- try: war, sadness, memory, death, home, fear, night.
```

That honesty is the point: a Markov chain cannot write about what its corpus
never mentions, and silently ranking at random would hide it.

### Optional: the LLM layer

Everything above runs without it. `--llm` adds two things the corpus genuinely
can't do — expanding an out-of-vocabulary theme into words the corpus *might*
contain, and repairing grammar without changing vocabulary or line length.

```bash
export ANTHROPIC_API_KEY=...
python apps/cypher.py --theme betrayal --llm
```

The LLM deliberately does **not** write the verse. If it did, none of the
engine would be doing any work. Without a key, `--llm` prints a notice and
continues offline.

---

## Layout

```
apps/           poet.py (A1 batch)   cypher.py (A3 interactive)   midi.py
src/cc/
  verse/        the shared engine — corpus, markov, syllables, rhyme, theme, score, llm
  recipes/      A2 genetic algorithm
  music/        MIDI tokenisation and Markov continuation
  grammars/     House of Dust CFGs, sorting hat
notebooks/      01-scorer-teardown.ipynb — the evidence, with plots
data/corpus/    poemsCC.txt + SOURCES.md
  styles/       mumble, storytelling, drill — original seeds, expandable
docs/logbooks/  the three original PDF reports
reference/      third-party material and our unmodified originals
outputs/        committed sample output
```

## Provenance

Coursework by **group 35** (Rohan Pasricha, Piyush Dash, Andrei Mestani) for
Assignments 1 and 2, and **group 70** (same three) for Assignment 3. The
logbooks in `docs/logbooks/` are the primary sources, and every claim above is
quoted from them.

`reference/` contains material that is **not ours** — a cookie-recipe GA by
Titus Oosting, the baseline poetry notebook by Emilio Sanchez Olivares and
Saket Narendra, and tutor-provided NLTK material — kept for comparison and
attributed in [`reference/README.md`](reference/README.md).

The corpus is copyrighted poetry reproduced as an academic inspiring set;
see [`data/corpus/SOURCES.md`](data/corpus/SOURCES.md). The MIT licence covers
the code only.

## What I'd do next

- Rebuild the Assignment 3 survey as a repeatable evaluation rather than three
  interviews. The feature requests those rappers made — flow control, genre
  presets, slang lexicons — map onto `syllables.py`, the scorer weights, and a
  swappable corpus, so they're testable now.
- More MIDI. The continuation model is sound and its training set is one loop;
  a folder of varied files would give it something to generalise from.
- Bigger inspiring sets. The rap seeds are ~100 bars each, which is enough to
  work and not enough to stay surprising; the ceiling here is corpus size, not
  model sophistication.
- Persist learned weights between sessions, so the tool remembers a
  collaborator rather than relearning them each time.
