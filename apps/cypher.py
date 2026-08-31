"""cypher -- a co-creative rap verse writer. Offline by default.

Assignment 3 (group 70) described a system where a human and a machine trade
bars on a theme the human chooses, with an "adaptive feedback mechanism" that
learns from the user's responses. This is that system, rebuilt on the
Assignment 1 engine and running with no network and no API key.

You write a bar; it offers three. Which one you take is a labelled preference
over the scorer's terms, so the weights move toward what you keep choosing --
see :mod:`cc.verse.preference`. Ask for ``/weights`` to see what it has learned.

    python apps/cypher.py --styles                      list inspiring sets
    python apps/cypher.py --style drill --theme cold
    python apps/cypher.py --style storytelling --syllables 14

Commands inside the session:

    /theme <words>    change the theme
    /style <name>     switch inspiring set
    /syllables <n>    change the target line length
    /weights          show what the session has learned about your taste
    /rhymes <word>    ask for words that rhyme with <word>
    /more             re-roll the suggestions for your last bar
    /show             print the verse so far
    /save [file]      write the verse to outputs/poems/
    /help             list commands
    /quit             leave
"""

from __future__ import annotations

import argparse
import random
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cc.verse import corpus, llm, rhyme, syllables  # noqa: E402
from cc.verse.markov import LineGenerator  # noqa: E402
from cc.verse.preference import PreferenceLearner  # noqa: E402
from cc.verse.score import LineScorer, is_near_duplicate  # noqa: E402
from cc.verse.theme import ThemeSpace  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "poems"

_COMMANDS = __doc__[__doc__.index("Commands inside"):]
_BANNER = __doc__.split("    python apps/cypher.py --styles")[0].strip()


class Cypher:
    """Session state: the verse, the theme, the meter, the learned weights."""

    def __init__(self, style: str = "poetry", theme: str = "",
                 syllable_target: int = 10, pool: int = 250,
                 seed: int | None = None, use_llm: bool = False) -> None:
        if seed is not None:
            random.seed(seed)
        self.use_llm = use_llm and llm.available()
        self.theme = theme
        self.syllable_target = syllable_target
        self.pool = pool

        # One learner for the whole session: switching style should not throw
        # away what we have learned about how this person likes to write.
        self.learner = PreferenceLearner()

        self.verse: list[tuple[str, str]] = []
        self.used_endings: set[str] = set()
        self.used_lines: set[str] = set()
        self._theme_extra: list[str] = []
        self.load_style(style)

    # -------------------------------------------------------------- corpus

    def load_style(self, style: str) -> None:
        """Point the generator and theme space at a different inspiring set."""
        self.style = style
        lines = corpus.load_lines(style=style)
        self.space = ThemeSpace.from_corpus(lines)
        self.generator = LineGenerator(corpus.load_text(style=style))
        self.scorer = LineScorer(self.space, self.learner.weights)
        self._theme_extra = []

    # ------------------------------------------------------------- machine

    def effective_theme(self) -> str:
        """The theme, widened by the LLM when that layer is switched on."""
        if not self.use_llm or not self.theme:
            return self.theme
        if not self._theme_extra:
            self._theme_extra = llm.expand_theme(self.theme)
        return " ".join([self.theme, *self._theme_extra])

    def suggest(self, rhyme_with: str = "", k: int = 3):
        """Top ``k`` machine bars answering ``rhyme_with``."""
        # A bar of N syllables needs at most N words (all monosyllabic); the
        # slack lets the chain find a natural ending rather than truncating.
        max_words = self.syllable_target + 4
        candidates = [
            c for c in self.generator.candidates(self.pool, max_words=max_words)
            if c.strip().lower() not in self.used_lines
            and not is_near_duplicate(c, [ln for _, ln in self.verse])
        ]
        ranked = self.scorer.rank(
            candidates,
            theme=self.effective_theme(),
            rhyme_with=rhyme_with,
            syllable_target=self.syllable_target,
            used_endings=self.used_endings,
        )
        return ranked[:k]

    def add(self, speaker: str, line: str) -> None:
        self.verse.append((speaker, line))
        self.used_endings.add(rhyme.last_word(line))
        self.used_lines.add(line.strip().lower())

    # -------------------------------------------------------------- output

    def header(self) -> str:
        return (f"[style: {self.style}  theme: {self.theme or 'none'}  "
                f"meter: {self.syllable_target} syllables]")

    def render(self) -> str:
        rows = []
        for speaker, line in self.verse:
            tag = "you" if speaker == "you" else " me"
            rows.append(f"{tag} | {line}")
        return self.header() + "\n" + "\n".join(rows)

    def plain(self) -> str:
        return "\n".join(line for _, line in self.verse)

    def save(self, name: str | None = None) -> Path:
        OUT.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        slug = (self.theme or "verse").replace(" ", "-")[:24]
        path = OUT / (name or f"cypher-{self.style}-{slug}-{stamp}.txt")
        weights = self.learner.snapshot()
        header = (
            "# cypher verse\n"
            f"# style: {self.style}\n"
            f"# theme: {self.theme}\n"
            f"# meter: {self.syllable_target} syllables\n"
            f"# learned weights after {self.learner.updates} choices: "
            + ", ".join(f"{k}={v:.2f}" for k, v in weights.items())
            + "\n\n"
        )
        path.write_text(header + self.plain() + "\n", encoding="utf-8")
        return path


# ------------------------------------------------------------------ helpers


def list_styles() -> None:
    print("inspiring sets available:\n")
    for name in corpus.available_styles():
        info = corpus.stats(name)
        print(f"  {name:<14} {info['lines']:>4} lines  "
              f"{info['distinct_words']:>4} distinct words   {corpus.describe(name)}")
    print(f"\n  add your own: drop a .txt into {corpus.STYLE_DIR}")
    print("  one bar per line; it will be listed here automatically.")


def warn_unknown_theme(cypher: Cypher) -> None:
    """Tell the user plainly when the corpus cannot support their theme."""
    if not cypher.theme:
        return
    known = cypher.space.known(cypher.theme)
    if known:
        near = ", ".join(w for w, _ in cypher.space.neighbours(known[0], 6))
        print(f"    theme words found in corpus: {', '.join(known)}")
        print(f"    corpus associates these with it: {near}")
    else:
        print(f"    NOTE: none of '{cypher.theme}' appears in the '{cypher.style}'")
        print("    inspiring set, so theme steering is off for now. Try /style")
        print("    to switch set, or a theme the corpus knows.")


def run_demo(cypher: Cypher, turns: int) -> None:
    """Machine writes both sides -- for tests and non-interactive demos.

    It also simulates a collaborator who consistently prefers the
    strongest-rhyming option, so the learning loop is exercised and visible
    without anyone having to type.
    """
    prev_end = ""
    for i in range(turns):
        picks = cypher.suggest(rhyme_with=prev_end, k=3)
        if not picks:
            break
        chosen = max(picks, key=lambda s: s.parts.get("rhyme", 0.0))
        cypher.learner.update(chosen, [p for p in picks if p is not chosen])
        cypher.add("you" if i % 2 == 0 else "me", chosen.line)
        prev_end = rhyme.last_word(chosen.line)

    print(cypher.render())
    print()
    print(cypher.learner.summary())


def machine_turn(cypher: Cypher, prev_end: str) -> str | None:
    """Offer suggestions, take the user's pick, learn from it."""
    picks = cypher.suggest(rhyme_with=prev_end, k=3)
    if not picks:
        print("    (no candidates -- try /more)")
        return None

    print("\n    pick a bar, type your own, or press enter for [1]:")
    for i, s in enumerate(picks, 1):
        bits = " ".join(f"{k}:{v:.2f}" for k, v in s.parts.items())
        print(f"      [{i}] {s.line}")
        print(f"          {syllables.count(s.line)} syl   {bits}")

    try:
        choice = input("    > ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return None

    if choice.isdigit() and 1 <= int(choice) <= len(picks):
        chosen = picks[int(choice) - 1]
        # This is the feedback signal: the user compared three scored options
        # and took one. A line they typed themselves has no term breakdown, so
        # there is nothing to learn from it.
        deltas = cypher.learner.update(chosen, [p for p in picks if p is not chosen])
        if deltas:
            moved = ", ".join(f"{k} {v:+.2f}" for k, v in deltas.items())
            print(f"    (learned: {moved})")
        return chosen.line

    return choice or picks[0].line


def repl(cypher: Cypher) -> None:
    print(_BANNER)
    print(f"\n    style: {cypher.style} -- {corpus.describe(cypher.style)}")
    print(f"    theme: {cypher.theme or '(none set -- use /theme)'}")
    warn_unknown_theme(cypher)
    print("\n    Type a bar and press enter. /help for commands.\n")

    prev_end = ""
    while True:
        try:
            raw = input("you | ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not raw:
            continue

        if raw.startswith("/"):
            cmd, _, arg = raw[1:].partition(" ")
            cmd, arg = cmd.lower(), arg.strip()

            if cmd in ("quit", "q", "exit"):
                break
            if cmd == "help":
                print(_COMMANDS)
                continue
            if cmd == "theme":
                cypher.theme = arg
                print(f"    theme -> {arg or '(none)'}")
                warn_unknown_theme(cypher)
                continue
            if cmd == "style":
                try:
                    cypher.load_style(arg)
                except ValueError as exc:
                    print(f"    {exc}")
                    continue
                print(f"    style -> {cypher.style} ({corpus.describe(cypher.style)})")
                warn_unknown_theme(cypher)
                continue
            if cmd == "weights":
                print(cypher.learner.summary())
                continue
            if cmd in ("syllables", "syl"):
                if arg.isdigit():
                    cypher.syllable_target = int(arg)
                    print(f"    meter -> {arg} syllables")
                else:
                    print("    usage: /syllables 12")
                continue
            if cmd == "rhymes":
                word = arg or prev_end
                words = rhyme.rhymes_for(word, 18) if word else []
                found = ", ".join(words) if words else "(none found)"
                print(f"    rhymes for '{word}': {found}")
                continue
            if cmd == "show":
                print(cypher.render())
                continue
            if cmd == "save":
                print(f"    saved -> {cypher.save(arg or None)}")
                continue
            if cmd != "more":
                print(f"    unknown command '/{cmd}' -- /help for the list")
                continue
        else:
            cypher.add("you", raw)
            prev_end = rhyme.last_word(raw)
            print(f"    ({syllables.count(raw)} syllables, ends on '{prev_end}')")

        line = machine_turn(cypher, prev_end)
        if line is None:
            continue
        cypher.add("me", line)
        prev_end = rhyme.last_word(line)
        print(f" me | {line}\n")

    if cypher.verse:
        print("\n" + cypher.render())
        print()
        print(cypher.learner.summary())
        print(f"\nsaved -> {cypher.save()}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Co-creative rap verse writer (offline).")
    ap.add_argument("--style", default="poetry", help="inspiring set to write from")
    ap.add_argument("--styles", action="store_true", help="list inspiring sets and exit")
    ap.add_argument("--theme", default="", help="what the verse is about")
    ap.add_argument("--syllables", type=int, default=10, help="target bar length")
    ap.add_argument("--pool", type=int, default=250, help="candidates generated per turn")
    ap.add_argument("--seed", type=int, default=None, help="fix randomness for reproducibility")
    ap.add_argument("--demo", type=int, metavar="N", default=0,
                    help="write N bars non-interactively and exit")
    ap.add_argument("--llm", action="store_true",
                    help="widen the theme with Claude (needs ANTHROPIC_API_KEY)")
    args = ap.parse_args()

    if args.styles:
        list_styles()
        return

    if args.llm and not llm.available():
        print("    --llm requested but unavailable (no anthropic package or no")
        print("    ANTHROPIC_API_KEY). Continuing fully offline.\n")

    try:
        cypher = Cypher(style=args.style, theme=args.theme,
                        syllable_target=args.syllables, pool=args.pool,
                        seed=args.seed, use_llm=args.llm)
    except ValueError as exc:
        print(exc)
        return

    if args.demo:
        print(f"    style: {cypher.style} -- {corpus.describe(cypher.style)}")
        warn_unknown_theme(cypher)
        run_demo(cypher, args.demo)
    else:
        repl(cypher)


if __name__ == "__main__":
    main()
