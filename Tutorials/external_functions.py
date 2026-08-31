from IPython.display import clear_output
from time import sleep
import random as rd

rules = {
    "S": [
        ["The", "N", "V"],
        ["A", "N", "V"]
    ],
    "N": [
        ["Adj", "animal"],
        ["Adj", "bird"],
        ["Adj", "fish"]
    ],
    "V": [
        ["flies", "A"],
        ["swims", "A"],
        ["runs", "A"]
    ],
    "Adj": [
        ["Fast"],
        ["Colorful"],
        ["Nocturnal"],
        ["Gentle"],
        ["Loud"]
    ],
    "A": [
        ["and", "the", "N", "Va"],
        ["and", "the", "N", "Va", "A"]
    ],
    "Va": [
        ["sings"],
        ["chirps"],
        ["lays eggs"],
        ["hunts"]
    ]
}

def generate_items(items):
    for item in items:
        if isinstance(item, list):
            for subitem in generate_items(item):
                yield subitem
        else:
            yield item

def generate_sentence():
    result = ["S"]
    result = expansion(result)
    final = to_string(result)
    return final

def expansion(start):
    for element in start:
        if element in rules:
            loc = start.index(element)
            start[loc] = rd.choice(rules[element])
        result = [item for item in generate_items(start)]

    for item in result:
        if not isinstance(item, list):
            if item in rules:
                result = expansion(result)

    return result

def to_string(result):
    return ' '.join(result)

for i in range(10):
    clear_output(wait=True)
    print(generate_sentence())
    sleep(5)
