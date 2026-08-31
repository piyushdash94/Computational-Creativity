"""Recipe generation by genetic algorithm -- Assignment 2, with the sign fixed.

The submitted version (``reference/originals/A2_recipe_ga.py``) had one
character wrong, and it inverted the entire experiment.

The logbook states the goal plainly: the algorithm "evolve[s] a composite
recipe that maximized the incorporation of diverse ingredients", and describes
the selection step as preferring "solutions with better fitness scores -- which
are a sign of a wider range of distinctive ingredients".

The fitness function was::

    return len(included_ingredients)

and ``geneticalgorithm`` **minimises** its objective. So the run spent 100
generations searching for the composite recipe with the *fewest* distinct
ingredients. The convergence plot in the report shows exactly that: the
objective falls from 30 to 11 and flattens. The report reads the descent as
progress -- "a drop in the objective function indicates that the algorithm is
getting closer to its ideal answer" -- but what the descent measures is
diversity being destroyed.

The report even records the symptom without connecting it to the cause: "we
keep facing the issue of ingredients repeating themselves ... it is either
flour or butter", which is what you get when the search is rewarded for
collapsing onto the recipes that overlap most.

The fix is ``return -len(included_ingredients)``. :func:`compare` runs both and
plots them together.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]
COOKIES = ROOT / "data" / "recipes" / "cookies.json"

ALGORITHM_PARAMS = {
    "max_num_iteration": 100,
    "population_size": 100,
    "mutation_probability": 0.3,
    "elit_ratio": 0.01,
    "crossover_probability": 0.5,
    "crossover_type": "uniform",
    "max_iteration_without_improv": None,
    "parents_portion": 0.3,
}


@dataclass
class Ingredient:
    amount: str
    unit: str
    ingredient: str

    @property
    def key(self) -> tuple[str, str, str]:
        return (self.amount, self.unit, self.ingredient)

    def __str__(self) -> str:
        unit = f" {self.unit}" if self.unit else ""
        return f"{self.amount}{unit} {self.ingredient}".replace("_", " ")


@dataclass
class Recipe:
    name: str
    ingredients: list[Ingredient] = field(default_factory=list)


def load_recipes(path: Path | str | None = None) -> list[Recipe]:
    data = json.loads(Path(path or COOKIES).read_text(encoding="utf-8"))
    return [
        Recipe(
            name=r["name"],
            ingredients=[Ingredient(**i) for i in r["ingredients"]],
        )
        for r in data["recipes"]
    ]


def compose(indices, recipes: list[Recipe]) -> list[Ingredient]:
    """Build a composite recipe by unioning the selected recipes' ingredients."""
    seen: set[tuple[str, str, str]] = set()
    out: list[Ingredient] = []
    for raw in indices:
        recipe = recipes[int(raw) % len(recipes)]
        for ing in recipe.ingredients:
            if ing.key not in seen:
                seen.add(ing.key)
                out.append(ing)
    return out


def make_objective(recipes: list[Recipe], maximise_diversity: bool = True):
    """Build the objective function.

    ``geneticalgorithm`` minimises, so returning a positive ingredient count
    *minimises* diversity -- the Assignment 2 defect. Pass
    ``maximise_diversity=False`` to reproduce the original behaviour exactly.
    """
    sign = -1.0 if maximise_diversity else 1.0

    def objective(indices) -> float:
        return sign * len(compose(indices, recipes))

    return objective


def run(recipes: list[Recipe] | None = None, maximise_diversity: bool = True,
        params: dict | None = None):
    """Run the GA. Returns (composite ingredients, convergence curve)."""
    from geneticalgorithm import geneticalgorithm as ga

    recipes = recipes or load_recipes()
    bounds = np.array([[0, len(recipes) - 1]] * len(recipes))

    model = ga(
        function=make_objective(recipes, maximise_diversity),
        dimension=len(recipes),
        variable_type="int",
        variable_boundaries=bounds,
        algorithm_parameters=params or ALGORITHM_PARAMS,
        convergence_curve=False,
        progress_bar=False,
    )
    model.run()

    best = model.output_dict["variable"]
    return compose(best, recipes), model.report


def compare(recipes: list[Recipe] | None = None) -> dict:
    """Run the GA both ways and report what each converges to."""
    recipes = recipes or load_recipes()
    total = len({i.key for r in recipes for i in r.ingredients})

    fixed, fixed_curve = run(recipes, maximise_diversity=True)
    orig, orig_curve = run(recipes, maximise_diversity=False)

    return {
        "distinct_ingredients_available": total,
        "fixed": {"count": len(fixed), "curve": list(fixed_curve)},
        "original": {"count": len(orig), "curve": list(orig_curve)},
        "fixed_recipe": [str(i) for i in fixed],
        "original_recipe": [str(i) for i in orig],
    }
