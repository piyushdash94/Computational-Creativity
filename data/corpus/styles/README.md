# Rap inspiring sets

## These are original writing

Every line in `mumble.txt`, `storytelling.txt` and `drill.txt` was **written for
this repository**. They are not transcriptions, and they do not quote any
artist. Published rap lyrics are copyrighted and cannot ship in a public repo,
so shipping seeds we wrote ourselves is what makes the system runnable on a
clean checkout instead of runnable only for whoever assembled a private corpus.

They are seeds, not a finished corpus. Each is around 100–125 bars, which is
enough for the generator to work and to sound like its style, and not enough to
surprise you for long. **Expanding them is the point** — see below.

## The three styles

The styles are the three the Assignment 3 survey covered, because those
respondents are the only real evaluation this project has. Each asked for
something the corpus controls:

| Style | Form | Survey respondent asked for |
|---|---|---|
| `mumble` | Short bars, heavy repetition, ad-lib refrains, simple vocabulary, present tense | *"more customization options tailored to the nuances of mumble rap"* — flow over wordplay |
| `storytelling` | Long bars, past tense, named characters, scene and time markers, cause and effect | *"the incorporation of genre-specific settings"* — narrative coherence |
| `drill` | Terse declaratives, present tense, cold and sparse imagery, urban geography | *"more options catering to street slang and drill-specific language"* |

The formal differences are real and measurable, not decorative — the styles
produce visibly different theme neighbourhoods:

```
drill         cold  ->  colder, stairwell, flat, jacket, year
storytelling  mother ->  coins, row, cry, camera, wash
mumble        money ->  sleeping, while, loved, mind, fell
```

## Adding your own

Drop a `.txt` file in this directory, one bar per line. It is discovered
automatically:

```bash
cp my-bars.txt data/corpus/styles/boombap.txt
python apps/cypher.py --styles                 # boombap now listed
python apps/cypher.py --style boombap --theme summer
```

No registration step, no code change. `cc.verse.corpus.available_styles()`
globs this directory, so the file *is* the configuration.

### What makes a good inspiring set

- **Volume beats polish.** A Markov chain needs branch points. 500 mediocre
  bars generalise better than 100 excellent ones, because the chain can only
  recombine what shares vocabulary. Below roughly 100 lines it mostly echoes.
- **Consistent register.** Mixing styles in one file averages them into
  something that sounds like neither. One style per file.
- **One bar per line.** The model treats each line as a unit, so line breaks
  are load-bearing — a wrapped paragraph becomes one enormous "bar".
- **Repeat your vocabulary.** Words that appear in several different contexts
  are what let the chain pivot. A file where every line uses unique words is a
  file the chain can only play back.
- **Mind the theme words.** `--theme` can only steer toward vocabulary the
  corpus actually contains. If you want to write about betrayal, the corpus
  needs to talk about betrayal. The system will tell you when it can't.

### Where to source lines legally

Your own writing is the obvious answer, and the best one — the whole point of a
co-creative tool is that the corpus is yours. Beyond that: public-domain verse
(Project Gutenberg), Creative Commons–licensed lyrics, transcripts you have
rights to, or text you generate yourself. Do not paste in commercial lyrics and
push the result to a public repository.
