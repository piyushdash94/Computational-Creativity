import numpy as np
from geneticalgorithm import geneticalgorithm as ga

# Define the inspiring set database (ingredients)
inspiring_set = {
    "flour": ["all-purpose flour", "whole wheat flour", "cake flour"],
    "sugar": ["white sugar", "brown sugar", "honey"],
    "fat": ["butter", "vegetable oil", "shortening"],
    "liquid": ["milk", "buttermilk", "water"],
    "flavor": ["vanilla extract", "cocoa powder", "cinnamon"]
}

# Function to create a random recipe
def generate_random_recipe():
    recipe = {}
    for category, options in inspiring_set.items():
        recipe[category] = np.random.choice(options)
    return recipe

# Function to evaluate the fitness of a recipe (simple example)
def evaluate_recipe(recipe):
    # Convert the recipe from a NumPy array to a dictionary with corrected indices
    recipe_dict = {
        category: inspiring_set[category][int(index) % len(inspiring_set[category])] 
        for category, index in zip(inspiring_set.keys(), recipe)
    }
    
    # Flatten the lists in inspiring_set values and then calculate fitness
    flat_inspiring_set = [item for sublist in inspiring_set.values() for item in sublist]
    return len(set(recipe_dict.values()) & set(flat_inspiring_set))

# Function to mutate a recipe
def mutate_recipe(recipe):
    mutated_recipe = recipe.copy()
    category_to_mutate = np.random.choice(list(inspiring_set.keys()))
    mutated_recipe[category_to_mutate] = np.random.choice(inspiring_set[category_to_mutate])
    return mutated_recipe

# Define the genetic algorithm parameters
varbound = np.array([[0, len(inspiring_set)-1]] * len(inspiring_set))
algorithm_param = {
    'max_num_iteration': 100,
    'population_size': 10,
    'mutation_probability': 0.1,
    'elit_ratio': 0.01,
    'crossover_probability': 0.5,
    'crossover_type': 'uniform',
    'max_iteration_without_improv': None,
    'parents_portion': 0.3  # Add this line
}

model = ga(function=evaluate_recipe, dimension=len(inspiring_set), variable_type='int', variable_boundaries=varbound,
           algorithm_parameters=algorithm_param)


# Run the genetic algorithm
model.run()

# Get the best recipe found
best_recipe_index = model.output_dict['variable']
best_recipe = {category: inspiring_set[category][int(index) % len(inspiring_set[category])] for category, index in zip(inspiring_set.keys(), best_recipe_index)}

# Print the best recipe
print("Best Recipe:")
for category, ingredient in best_recipe.items():
    print(f"{category}: {ingredient}")