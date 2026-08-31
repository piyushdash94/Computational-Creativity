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

# Step 1: Read the inspiring set from a text file
inspiring_set = []
with open(r"poemsCC1.txt") as file:
    inspiring_set = [line.strip() for line in file]

# Step 2: Combine all inspiring poems into a single text
inspiring_text = "\n".join(inspiring_set)

# Step 3: Create a Markov chain text model with spaCy integration
text_model = POSifiedText(inspiring_text)

# Step 4: Generate a poem with 5 lines
poem = ""
for _ in range(5):
    line = text_model.make_sentence()
    if line:
        poem += line + "\n"

# Step 5: Print the generated poem
print(poem)




