"""cypher -- a co-creative rap verse writer. Offline by default.

Assignment 3 (group 70) described a system where a human and a machine trade
bars on a theme the human chooses. This is that system, rebuilt on the
Assignment 1 engine and running with no network and no API key: the Markov
model proposes lines from the inspiring set, and the scorer picks the ones that
rhyme with your last bar, land on your syllable count, and sit closest to your
theme.

You write a bar, it answers. You pick from its suggestions or overrule them.

    python apps/cypher.py --theme "war"
    python apps/cypher.py --theme "sadness" --syllables 12 --demo 6

Commands inside the session:

    /theme <words>    change the theme
    /syllables <n>    change the target line length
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

from cc.verse import llm, rhyme, syllables  # noqa: E402
from cc.verse.corpus import load_lines, load_text  # noqa: E402
from cc.verse.markov import LineGenerator  # noqa: E402
from cc.verse.score import LineScorer, Weights, is_near_duplicate  # noqa: E402
from cc.verse.theme import ThemeSpace  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "poems"

_COMMANDS = __doc__[__doc__.index("Commands inside"):]
_BANNER = __doc__.split("Commands inside")[0].strip()


class Cypher:
    """Holds the session state: the verse so far, the theme, the meter."""

    def __init__(self, theme: str = "", syllable_target: int = 10,
                 pool: int = 250, seed: int | None = None,
                 use_llm: bool = False) -> None:
        if seed is not None:
            random.seed(seed)
        self.use_llm = use_llm and llm.available()
        self.space = ThemeSpace.from_corpus(load_lines())
        self.generator = LineGenerator(load_text())
        self.scorer = LineScorer(self.space, Weights())
        self.theme = theme
        self.syllable_target = syllable_target
        self.pool = pool
        self.verse: list[tuple[str, str]] = []
        self.used_endings: set[str] = set()
        self.used_lines: set[str] = set()
        self._theme_extra: list[str] = []

    # ------------------------------------------------------------- machine

    def suggest(self, rhyme_with: str = "", k: int = 3):
        """Top ``k`` machine bars answering ``rhyme_with``."""
        # Exclude lines already in the verse outright. The freshness term is a
        # soft penalty on repeated *end words*, which a strong theme-and-rhyme
        # score can outweigh -- and did, producing the same bar three times.
        # Verbatim repetition is never what the collaborator wants, so it is a
        # hard filter rather than a weight.
        candidates = [
            c for c in self.generator.candidates(self.pool)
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

    def effective_theme(self) -> str:
        """The theme, widened by the LLM when that layer is switched on.

        The extra words are only useful insofar as the corpus contains them --
        :meth:`ThemeSpace.score` ignores anything out of vocabulary -- so this
        broadens what can match without letting the LLM invent the ranking.
        """
        if not self.use_llm or not self.theme:
            return self.theme
        if not self._theme_extra:
            self._theme_extra = llm.expand_theme(self.theme)
        return " ".join([self.theme, *self._theme_extra])

    def add(self, speaker: str, line: str) -> None:
        self.verse.append((speaker, line))
        self.used_endings.add(rhyme.last_word(line))
        self.used_lines.add(line.strip().lower())

    # -------------------------------------------------------------- output

    def render(self) -> str:
        head = f"[theme: {self.theme or 'none'}  meter: {self.syllable_target} syllables]"
        rows = []
        for speaker, line in self.verse:
            tag = "you" if speaker == "you" else " me"
            rows.append(f"{tag} | {line}")
        return head + "\n" + "\n".join(rows)

    def plain(self) -> str:
        return "\n".join(line for _, line in self.verse)

    def save(self, name: str | None = None) -> Path:
        OUT.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        slug = (self.theme or "verse").replace(" ", "-")[:24]
        path = OUT / (name or f"cypher-{slug}-{stamp}.txt")
        header = (
            "# cypher verse\n"
            f"# theme: {self.theme}\n"
            f"# meter: {self.syllable_target} syllables\n\n"
        )
        path.write_text(header + self.plain() + "\n", encoding="utf-8")
        return path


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
        print(f"    NOTE: none of '{cypher.theme}' appears in the inspiring set,")
        print("    so theme steering is off. The corpus is 'Sadness and War' --")
        print("    try: war, sadness, memory, death, home, fear, night.")


def run_demo(cypher: Cypher, turns: int) -> None:
    """Machine writes both sides -- for tests and non-interactive demos."""
    prev_end = ""
    for i in range(turns):
        picks = cypher.suggest(rhyme_with=prev_end, k=1)
        if not picks:
            break
        line = picks[0].line
        cypher.add("you" if i % 2 == 0 else "me", line)
        prev_end = rhyme.last_word(line)
    print(cypher.render())


def _machine_turn(cypher: Cypher, prev_end: str) -> str | None:
    """Offer suggestions, take the user's pick, return the chosen bar."""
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
        return picks[int(choice) - 1].line
    return choice or picks[0].line


def repl(cypher: Cypher) -> None:
    print(_BANNER)
    print(f"\n    theme: {cypher.theme or '(none set -- use /theme)'}")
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
            # /more falls through to re-suggest against prev_end
        else:
            cypher.add("you", raw)
            prev_end = rhyme.last_word(raw)
            print(f"    ({syllables.count(raw)} syllables, ends on '{prev_end}')")

        line = _machine_turn(cypher, prev_end)
        if line is None:
            continue
        cypher.add("me", line)
        prev_end = rhyme.last_word(line)
        print(f" me | {line}\n")

    if cypher.verse:
        print("\n" + cypher.render())
        print(f"\nsaved -> {cypher.save()}")


def main() -> None:
    ap = argparse.ArgumentParser(description="Co-creative rap verse writer (offline).")
    ap.add_argument("--theme", default="", help="what the verse is about")
    ap.add_argument("--syllables", type=int, default=10, help="target bar length")
    ap.add_argument("--pool", type=int, default=250, help="candidates generated per turn")
    ap.add_argument("--seed", type=int, default=None, help="fix randomness for reproducibility")
    ap.add_argument("--demo", type=int, metavar="N", default=0,
                    help="write N bars non-interactively and exit")
    ap.add_argument("--llm", action="store_true",
                    help="widen the theme with Claude (needs ANTHROPIC_API_KEY)")
    args = ap.parse_args()

    if args.llm and not llm.available():
        print("    --llm requested but unavailable (no anthropic package or no")
        print("    ANTHROPIC_API_KEY). Continuing fully offline.\n")

    cypher = Cypher(theme=args.theme, syllable_target=args.syllables,
                    pool=args.pool, seed=args.seed, use_llm=args.llm)
    if args.demo:
        warn_unknown_theme(cypher)
        run_demo(cypher, args.demo)
    else:
        repl(cypher)


if __name__ == "__main__":
    main()
