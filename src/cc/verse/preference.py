"""Learning the collaborator's preferences from the choices they make.

The Assignment 3 report promises an "Adaptive Feedback Mechanism":

> The system incorporates an adaptive feedback mechanism that allows users to
> provide feedback on generated lyrics. This feedback loop helps fine-tune
> subsequent outputs, ensuring continuous improvement and aligning with the
> user's evolving preferences.

Nothing in the original delivered that, and the first version of ``cypher``
here did not either: it showed three suggestions, and picking one decided which
line entered the verse and nothing else. The next turn was ranked exactly as it
would have been.

This closes the loop. Every suggestion already carries its term breakdown --
``theme=0.06 rhyme=1.00 meter=1.00`` -- so choosing one line over two others is
a *labelled preference* over feature vectors. If you consistently take the
strongly-rhyming option over the strongly-on-theme one, rhyme deserves more
weight in your sessions.

The rule is the classic perceptron-style update: move each weight in proportion
to how much better the chosen line scored on that term than the ones passed
over.

    w_t  <-  w_t + lr * (chosen_t - mean(rejected_t))

No feedback means no movement, which is the correct behaviour -- picking the
option the scorer already ranked first mostly confirms the current weights.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .score import Scored, Weights

# Keep weights positive and bounded. A term that falls to zero can never
# recover, because it stops influencing the ranking and so stops generating
# evidence about itself.
MIN_WEIGHT = 0.05
MAX_WEIGHT = 3.0


@dataclass
class PreferenceLearner:
    """Adjusts scorer weights from the choices a collaborator makes."""

    weights: Weights = field(default_factory=Weights)
    learning_rate: float = 0.35
    updates: int = 0
    history: list[dict[str, float]] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.initial = Weights(
            theme=self.weights.theme,
            rhyme=self.weights.rhyme,
            meter=self.weights.meter,
            freshness=self.weights.freshness,
        )

    # ---------------------------------------------------------------- learn

    def update(self, chosen: Scored, rejected: list[Scored]) -> dict[str, float]:
        """Learn from one decision. Returns the per-term weight deltas.

        ``chosen`` is the suggestion the user took; ``rejected`` are the ones
        shown alongside it and passed over. A line the user typed themselves
        carries no term breakdown, so callers should skip those -- we can only
        learn from a choice between options we scored.
        """
        if not rejected:
            return {}

        deltas: dict[str, float] = {}
        for term in ("theme", "rhyme", "meter", "fresh"):
            if term not in chosen.parts:
                continue
            others = [r.parts[term] for r in rejected if term in r.parts]
            if not others:
                continue

            gap = chosen.parts[term] - sum(others) / len(others)
            if abs(gap) < 1e-9:
                continue

            attribute = "freshness" if term == "fresh" else term
            current = getattr(self.weights, attribute)
            updated = _clamp(current + self.learning_rate * gap)
            setattr(self.weights, attribute, updated)
            deltas[attribute] = updated - current

        if deltas:
            self.updates += 1
            self.history.append(self.snapshot())
        return deltas

    # --------------------------------------------------------------- report

    def snapshot(self) -> dict[str, float]:
        return {
            "theme": self.weights.theme,
            "rhyme": self.weights.rhyme,
            "meter": self.weights.meter,
            "freshness": self.weights.freshness,
        }

    def drift(self) -> dict[str, float]:
        """How far each weight has moved from where it started."""
        start = {
            "theme": self.initial.theme,
            "rhyme": self.initial.rhyme,
            "meter": self.initial.meter,
            "freshness": self.initial.freshness,
        }
        return {k: v - start[k] for k, v in self.snapshot().items()}

    def summary(self) -> str:
        """A human-readable bar chart of what the session has learned."""
        if not self.updates:
            return ("    no preferences learned yet -- pick between suggestions\n"
                    "    and the scorer will start adapting")

        rows = ["    learned from {} choice{}:".format(
            self.updates, "" if self.updates == 1 else "s")]
        drift = self.drift()
        for term, value in self.snapshot().items():
            bar = "#" * max(1, round(value * 12))
            move = drift[term]
            arrow = "  " if abs(move) < 0.01 else (" ^" if move > 0 else " v")
            rows.append(f"      {term:<10}{value:>5.2f}{arrow}  {bar}")
        rows.append(f"    leading preference: {self.leading()}")
        return "\n".join(rows)

    def leading(self) -> str:
        """The term this collaborator has shown the most preference for."""
        drift = self.drift()
        term = max(drift, key=lambda k: drift[k])
        return term if drift[term] > 0.01 else "none yet"


def _clamp(value: float) -> float:
    return max(MIN_WEIGHT, min(MAX_WEIGHT, value))
