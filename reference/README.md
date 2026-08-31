# Third-party reference material

**Nothing in this directory is my work.** It is kept because the rebuilt code
in `src/` refers to it, and because a claim like "the scorer never measured
rhyme" is only checkable if the original is here to read.

## Not mine

| File | Author | What it is |
|---|---|---|
| `recipes/cookie_class_oosting.py` | Titus Oosting (s2683466) | A cookie-recipe genetic algorithm. Course reference material, unrelated to my Assignment 2. Its data files (`DataImport - *.csv`) and `pics/` were never part of this folder, so it does not run. |
| `recipes/logbook_oosting.ipynb` | Titus Oosting (s2683466) | The logbook for the above. |
| `poetry/baseline-sanchez-narendra.ipynb` | Emilio Sanchez Olivares & Saket Narendra | The "Bad Poets Society" notebook our Assignment 1 started from. |
| `poetry/rnn-markov-kaggle.ipynb` | Kaggle, adapted from [robbiebarrat/rapping-neural-network](https://github.com/robbiebarrat/rapping-neural-network) | RNN + Markov poetry generator. Source of the `bars` / `last_words` naming that survives in our code, and of the `pronouncing`-based rhyme handling we should have used in 2023 and now do. |
| `house-of-dust-nltk.ipynb` | Course tutor | NLTK context-free-grammar implementation of Alison Knowles' *House of Dust* (1967). |

## Mine, kept unmodified

`originals/` holds our submitted code exactly as it was handed in. The rewrites
in `src/` cite these files by name, and `apps/poet.py --compare` executes the
original scoring logic side by side with the replacement.

| File | Assignment |
|---|---|
| `originals/A1_poem_generator_CC35.py` | A1 — the submission: Markov + spaCy, generate 10, score, keep top 3 |
| `originals/A1_cosine_similarity.py` | A1 — the "Random Approach" of logbook §2.1: spaCy vectors + cosine similarity + LanguageTool |
| `originals/A1_markov_baseline.py` | A1 — the pure-Markov baseline |
| `originals/A2_recipe_ga.py` | A2 — the submission: composite recipes via `geneticalgorithm` |
| `originals/A2_recipe_ga_deadend.py` | A2 — an earlier five-slot design whose fitness is constant (see below) |

### Why the dead end is kept

`A2_recipe_ga_deadend.py` scores a recipe with:

```python
return len(set(recipe_dict.values()) & set(flat_inspiring_set))
```

Every value in `recipe_dict` is drawn *from* `flat_inspiring_set`, so the
intersection is the whole recipe and the function returns 5 for every
individual, every generation. The GA had a flat landscape and nothing to
optimise. It is a good, small example of a fitness function that looks
reasonable and cannot work, which is the theme of this repository.
