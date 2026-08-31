import numpy as np
from geneticalgorithm import geneticalgorithm as ga

# Define a list of example recipes
recipe_list = [
    {
        "name": "Classic Sugar Cookies",
        "ingredients": [
            {"amount": "200", "unit": "g", "ingredient": "unsalted_butter"},
            {"amount": "200", "unit": "g", "ingredient": "granulated_sugar"},
            {"amount": "2", "unit": "", "ingredient": "large_eggs"},
            {"amount": "1", "unit": "tsp", "ingredient": "vanilla_extract"},
            {"amount": "400", "unit": "g", "ingredient": "all-purpose_flour"},
            {"amount": "1/2", "unit": "tsp", "ingredient": "baking_powder"},
            {"amount": "1/4", "unit": "tsp", "ingredient": "salt"},
            {"amount": "additional", "unit": "", "ingredient": "additional_granulated_sugar (for_rolling)"},
            {"amount": "additional", "unit": "", "ingredient": "colored_sprinkles (optional)"}
        ]
    },
    {
        "name": "Cranberry Sugar Cookies",
        "ingredients": [
            {"amount": "150", "unit": "g", "ingredient": "unsalted butter"},
            {"amount": "150", "unit": "g", "ingredient": "granulated sugar"},
            {"amount": "1", "unit": "", "ingredient": "large egg"},
            {"amount": "1", "unit": "tsp", "ingredient": "vanilla extract"},
            {"amount": "225", "unit": "g", "ingredient": "all-purpose flour"},
            {"amount": "1/2", "unit": "tsp", "ingredient": "baking soda"},
            {"amount": "1/4", "unit": "tsp", "ingredient": "salt"},
            {"amount": "150", "unit": "g", "ingredient": "dried cranberries"}
        ]
    },
    {
        "name": "Lemon Glazed Sugar Cookies",
        "ingredients": [
            {"amount": "180", "unit": "g", "ingredient": "unsalted butter"},
            {"amount": "200", "unit": "g", "ingredient": "granulated sugar"},
            {"amount": "1", "unit": "", "ingredient": "large egg"},
            {"amount": "1", "unit": "tsp", "ingredient": "vanilla extract"},
            {"amount": "1", "unit": "tsp", "ingredient": "lemon zest"},
            {"amount": "375", "unit": "g", "ingredient": "all-purpose flour"},
            {"amount": "1/2", "unit": "tsp", "ingredient": "baking powder"},
            {"amount": "1/4", "unit": "tsp", "ingredient": "salt"},
            {"amount": "additional", "unit": "", "ingredient": "granulated sugar (for rolling)"},
            {"amount": "1", "unit": "cup", "ingredient": "powdered sugar (for glaze)"},
            {"amount": "2", "unit": "tbsp", "ingredient": "fresh lemon juice (for glaze)"}
        ]
    },
]

def evaluate_recipe(recipe):
    # Convert the recipe indices to integers
    recipe_indices = [int(index) for index in recipe]

    # Reconstruct the composite recipe
    composite_recipe = {"name": "Composite Recipe", "ingredients": []}
    included_ingredients = set()

    for index in recipe_indices:
        current_index = index % len(recipe_list)
        recipe = recipe_list[current_index]
        for ingredient_info in recipe["ingredients"]:
            ingredient_key = (ingredient_info["amount"], ingredient_info["unit"], ingredient_info["ingredient"])
            if ingredient_key not in included_ingredients:
                composite_recipe["ingredients"].append({
                    "amount": ingredient_info["amount"],
                    "unit": ingredient_info["unit"],
                    "ingredient": ingredient_info["ingredient"],
                    "type": ingredient_info.get("type", "")
                })
                included_ingredients.add(ingredient_key)

    # Return the fitness value based on the number of unique ingredients
    return len(included_ingredients)

def mutate_recipe(recipe, mutation_probability):
    mutated_recipe = recipe.copy()

    for category in mutated_recipe:
        # With a certain probability, replace the ingredient with a random one
        if np.random.rand() < mutation_probability:
            mutated_recipe[category] = np.random.choice([i["ingredient"] for i in np.random.choice(recipe_list)["ingredients"]])

    return mutated_recipe
    


# Define the genetic algorithm parameters
varbound = np.array([[0, len(recipe_list)-1]] * len(recipe_list))
algorithm_param = {
    'max_num_iteration': 100,
    'population_size': 100,
    'mutation_probability': 0.3,
    'elit_ratio': 0.01,
    'crossover_probability': 0.5,
    'crossover_type': 'uniform',
    'max_iteration_without_improv': None,
    'parents_portion': 0.3
}

model = ga(function=evaluate_recipe, dimension=len(recipe_list),
           variable_type='int', variable_boundaries=varbound, algorithm_parameters=algorithm_param)

# Run the genetic algorithm
model.run()

# Get the best recipe found
best_recipe_indices = model.output_dict['variable']

# Reconstruct the best composite recipe
composite_recipe = {"name": "Composite Recipe", "ingredients": []}
included_ingredients = set()

for index in best_recipe_indices:
    index = int(index)
    recipe = recipe_list[index]
    for ingredient_info in recipe["ingredients"]:
        ingredient_key = (ingredient_info["amount"], ingredient_info["unit"], ingredient_info["ingredient"])
        if ingredient_key not in included_ingredients:
            composite_recipe["ingredients"].append({
                "amount": ingredient_info["amount"],
                "unit": ingredient_info["unit"],
                "ingredient": ingredient_info["ingredient"],
                "type": ingredient_info.get("type", "")
            })
            included_ingredients.add(ingredient_key)

# Print the best composite recipe
print("Best Composite Recipe:")
print(f"Name: {composite_recipe['name']}")
for ingredient_info in composite_recipe["ingredients"]:
    print(f"{ingredient_info['amount']} {ingredient_info['unit']} of {ingredient_info['ingredient']} ({ingredient_info['type']})")