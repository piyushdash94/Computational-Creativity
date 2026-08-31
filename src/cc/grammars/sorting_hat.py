import random

def generate_animal(syllables):
    animal_candidates_3 = ['elephant', 'giraffe', 'kangaroo', 'lion', 'tiger', 'zebra']
    animal_candidates_1 = ['cat', 'dog', 'fox', 'owl', 'bat']

    return random.choice(animal_candidates_3) if syllables == 3 else random.choice(animal_candidates_1)

def stanza():
    houses = ['Gryffindor', 'Ravenclaw', 'Hufflepuff', 'Slytherin']
    house = random.choice(houses)

    animal1 = generate_animal(3)
    animal2 = generate_animal(1)

    adjectives = ['mysterious', 'wise', 'bravery', 'clever', 'loyal', 'sly']
    adj = random.choice(adjectives)

    return f"In the realm of {a(animal1)}, the spirit of {a(animal2)}\n" \
           f"You belong to {house} for you possess the essence of {adj}"

def a(word):
    result = 'a'
    first_phoneme = word[0].lower() if word else ''
    if first_phoneme in ['a', 'e', 'i', 'o', 'u']:
        result = 'an'
    return f"{result} {word}"

print(stanza())
