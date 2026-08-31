# Import the necessary libraries
import markovify
import spacy

# Load the spaCy model
nlp = spacy.load("en_core_web_sm")

# Custom Markovify class that incorporates spaCy for part-of-speech tagging and stop word removal
class POSifiedText(markovify.NewlineText):
    """
    A custom Markovify class that incorporates spaCy for part-of-speech tagging and stop word removal.

    This class is used to generate more grammatically correct and semantically meaningful text.
    """

    def word_split(self, sentence):
        """
        Split a sentence into words, removing stop words and punctuation.

        Args:
            sentence: A string containing the sentence to be split.

        Returns:
            A list of strings containing the words in the sentence, with stop words and punctuation removed.
        """

        words = [word.orth_ for word in nlp(sentence) if word.pos_ not in ["STOP"] and not word.is_punct]
        return words

    def word_join(self, words):
        """
        Join a list of words into a sentence.

        Args:
            words: A list of strings containing the words to be joined.

        Returns:
            A string containing the words joined into a sentence.
        """

        sentence = " ".join(words)
        return sentence

max_syllables = 8
max_length = 10
text_file = 'poemsCC1.txt'

def create_markov_model(text_file):
    """
    Create a Markov model from the input text file.

    Args:
        text_file: The path to the text file to be used to create the Markov model.

    Returns:
        A Markovify text model.
    """

    # Read the text file
    with open(text_file, "r", encoding='utf-8') as file:
        text = file.read()

    # Preprocess the text to remove stop words and punctuation
    text = nlp(text)
    text = [word.orth_ for word in text if word.pos_ not in ["STOP"] and not word.is_punct]

    # Create the Markov model
    text_model = markovify.NewlineText(text)

    return text_model

def count_syllables(line):
    """
    Count the syllables in a line.

    Args:
        line: A string containing the line to be counted.

    Returns:
        The number of syllables in the line.
    """

    vowels = 'aeiouy'
    line = line.lower().strip(".:;?!")
    count = sum(1 for word in line.split() if word and (word[0] in vowels or any(word[i] in vowels and word[i-1] not in vowels for i in range(1, len(word))) or (word.endswith('le') and len(word) > 2)))
    return count / max_syllables

# Step 1: Read the inspiring set from a text file
inspiring_set = []
with open(text_file) as file:
    inspiring_set = [line.strip() for line in file]

# Step 2: Combine all inspiring poems into a single text
inspiring_text = "\n".join(inspiring_set)

# Step 3: Create a Markov chain text model with spaCy integration and stop word removal
text_model = POSifiedText(inspiring_text)

# Step 4: Generate a poem with 10 lines
poem = ""
count = 0
while count < max_length:
    line = text_model.make_sentence(max_overlap_ratio=0.5, tries=100)
    if line and count_syllables(line) <= max_syllables:
        poem += line + "\n"
        count += 1

# Step 5: Print the generated poem
print(poem)
# step 6 : evaluate using a score function 

import spacy

def score_poem(poem):
  """Scores a poem based on syllable count, rhyme scheme, and grammatical correctness.

  Args:
    poem: A string containing the poem to be scored.

  Returns:
    A float score between 0 and 1, with higher scores indicating better poems.
  """

  # Count the syllables in each line of the poem.
  syllables = []
  for line in poem.split("\n"):
    syllables.append(count_syllables(line))

  # Check the rhyme scheme of the poem.
  rhyme_scheme = []
  for i in range(len(poem.split("\n")) - 1):
    if syllables[i] == syllables[i + 1]:
      rhyme_scheme.append("A")
    else:
      rhyme_scheme.append("B")

  # Check the grammatical correctness of the poem.
  nlp = spacy.load("en_core_web_sm")
  doc = nlp(poem)
  errors = 0
  for token in doc:
    if token.pos_ in ["NOUN", "VERB", "ADJECTIVE", "ADVERB"]:
      if token.tag_ != "NN" and token.tag_ != "VB" and token.tag_ != "JJ" and token.tag_ != "RB":
        errors += 1

  # Calculate the score of the poem.
  score = 0
  for syllable in syllables:
    if syllable <= max_syllables:
      score += 1
  for rhyme in rhyme_scheme:
    if rhyme == "A":
      score += 1
  score -= errors

  # Normalize the score to a value between 0 and 1.
  score /= (len(poem.split("\n")) + errors)

  return score
## Step 7: To generate 10 poems and get the best3 by using the score function above 