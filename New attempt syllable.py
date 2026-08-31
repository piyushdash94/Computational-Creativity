import markovify
import spacy
#import en_core_web_sm

# Load the spaCy model
nlp = spacy.load("en_core_web_sm")

# Custom Markovify class that incorporates spaCy for part-of-speech tagging
class POSifiedText(markovify.NewlineText):
    def word_split(self, sentence):
        words = [word.orth_ for word in nlp(sentence)]
        return words

    def word_join(self, words):
        sentence = " ".join(words)
        return sentence

maxsyllables = 8
max_length = 10
text_file = 'poemsCC1.txt'

def create_markov_model(text_file):
    # Create a Markov model from the input text file
    with open(text_file, "r", encoding='utf-8') as file:
        text = file.read()
    return markovify.NewlineText(text)

def count_syllables(line):
    # Count syllables in a line
    vowels = 'aeiouy'
    line = line.lower().strip(".:;?!")
    count = sum(1 for word in line.split() if word and (word[0] in vowels or any(word[i] in vowels and word[i-1] not in vowels for i in range(1, len(word))) or (word.endswith('le') and len(word) > 2)))
    return count / maxsyllables

# Step 1: Read the inspiring set from a text file
inspiring_set = []
with open(text_file) as file:
    inspiring_set = [line.strip() for line in file]

# Step 2: Combine all inspiring poems into a single text
inspiring_text = "\n".join(inspiring_set)

# Step 3: Create a Markov chain text model with spaCy integration
text_model = POSifiedText(inspiring_text)

# Step 4: Generate a poem with 10 lines
poem = ""
count = 0
while count < max_length:
    line = text_model.make_sentence(max_overlap_ratio=0.6, tries=100)
    if line and count_syllables(line) <= maxsyllables:
        poem += line + "\n"
        count += 1

# Step 5: Print the generated poem
print(poem)
