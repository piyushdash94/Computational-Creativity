# Inspiring sets: sources and attribution

> This file covers `poemsCC.txt`. The rap corpora in `styles/` are **original
> writing created for this repository** and carry no third-party rights — see
> [`styles/README.md`](styles/README.md).


`poemsCC.txt` is the inspiring set assembled for Assignment 1 by group 35
(Rohan Pasricha, Piyush Dash, Andrei Mestani), October 2023.

## Theme

The logbook records the editorial decision behind the selection:

> **Sadness and War.** We constantly hear of the plight of people around the
> world in punishing situations that are outside of their control. Poets often
> get their inspiration from their experiences and current events so we decided
> to have the theme of the inspiring set reflect the experiences of those
> affected most by recent events.

That theme is not incidental to the code. `cc.verse.theme` learns its word
vectors from this corpus alone, so the vocabulary the system can steer toward
is exactly the vocabulary these poems use. Ask `cypher` for a verse about
"betrayal" and it will tell you the corpus does not know the word.

## Attribution

The poems are reproduced here as an academic inspiring set for a computational
creativity experiment, not as a publication or anthology. Poems identified in
the logbook by name and author:

| Poem | Author |
|---|---|
| *War is never over* | Cecil L. Harrison |
| *War is..* | Cody S. Heldak |
| *A Sad Child* | Margaret Atwood |

The remaining material is drawn from 20th-century and contemporary poetry on
war, grief and depression. Rights remain with the respective authors and
publishers throughout; nothing here is offered under this repository's licence,
which covers the code only.

If you are an author or rights holder and would prefer a poem removed, open an
issue and it will be taken out.

## Swapping the corpus

Nothing in the engine is bound to this file. Every entry point accepts a path:

```python
from cc.verse.corpus import load_lines
from cc.verse.theme import ThemeSpace

space = ThemeSpace.from_corpus(load_lines("path/to/your/corpus.txt"))
```

```bash
python apps/cypher.py --theme grief    # uses data/corpus/poemsCC.txt
```

A public-domain substitute with a similar register -- Owen, Sassoon, Rosenberg
and Brooke are all on Project Gutenberg -- drops in without touching the code.
