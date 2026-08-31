#!/usr/bin/env python
# coding: utf-8

# In[13]:


import markovify
import spacy

#loading the spaCy model
nlp = spacy.load("en_core_web_sm")

#defined Markovify class which utilizes spaCy for pos tagging 
class POSifiedText(markovify.NewlineText):

    def word_join(self, words):
        
        #combine words into sentence.

        sentence = " ".join(words)
        return sentence
    
    def word_split(self, sentence):

        #split a sentence into words
        words = [word.orth_ for word in nlp(sentence) if word.pos_ not in ["STOP"] and not word.is_punct]
        return words

max_syllables = 20
max_length = 13
text_file = 'poemsCC.txt'

def create_markov_model(text_file):

    #import the inspiring set for use
    with open(text_file, "r", encoding='utf-8') as file:
        text = file.read()

    #preprocessing
    text = nlp(text)
    text = [word.orth_ for word in text if word.pos_ not in ["STOP"] and not word.is_punct]

    #model creation
    text_model = markovify.NewlineText(text)

    return text_model

def count_syllables(line):

    #Count the syllables in a line.

    vowels = 'aeiou'
    line = line.lower().strip(".:;?!")
    count = sum(1 for word in line.split() if word and (word[0] in vowels or any(word[i] in vowels and word[i-1] not in vowels for i in range(1, len(word))) or (word.endswith('le') and len(word) > 2)))
    return count / max_syllables


inspiring_set = []
with open(text_file) as file:
    inspiring_set = [line.strip() for line in file]

inspiring_text = "\n".join(inspiring_set)

text_model = POSifiedText(inspiring_text)


poem = ""
count = 0
while count < max_length:
    line = text_model.make_sentence(max_overlap_ratio=0.5, tries=100)
    if line and count_syllables(line) <= max_syllables:
        poem += line + "\n"
        count += 1


import spacy

def score_poem(poem):
  #Using factors like syllable count, rhyme scheme, and grammatical correctness we assign a score to the poems.


  syllables = []
  for line in poem.split("\n"):
      syllable_count = count_syllables(line)

      if syllable_count <= max_syllables:
          syllables.append(1)
      else:
          syllables.append(0)

  rhyme_score = 0
  for i in range(len(poem.split("\n")) - 1):
      if syllables[i] == syllables[i + 1]:
          rhyme_score += 1


  nlp = spacy.load("en_core_web_sm")
  doc = nlp(poem)
  grammatical_errors = 0
  for token in doc:
      if token.pos_ in ["NOUN", "VERB", "ADJECTIVE", "ADVERB"]:
          if token.tag_ != "NN" and token.tag_ != "VB" and token.tag_ != "JJ" and token.tag_ != "RB":
              grammatical_errors += 1

  # Calculating score.
  total_score = sum(syllables) + rhyme_score - grammatical_errors

  # Calculating max possible score
  max_possible_score = len(poem.split("\n"))

  # Normalization
  normalized_score = total_score / max_possible_score

  return normalized_score



def generate_and_score_poems(num_poems, num_to_keep):
    poems = []
    scores = []

    for _ in range(num_poems):
        poem = ""
        count = 0
        while count < max_length:
            line = text_model.make_sentence(max_overlap_ratio=0.5, tries=100)
            if line and count_syllables(line) <= max_syllables:
                poem += line + "\n"
                count += 1

        poems.append(poem)
        score = score_poem(poem)
        scores.append(score)

    # Sorting poems based on descending score
    poem_score_pairs = list(zip(poems, scores))
    poem_score_pairs.sort(key=lambda x: x[1], reverse=True)

    # keep the best poems
    top_poems = poem_score_pairs[:num_to_keep]

    return top_poems


num_generated_poems = 10
num_poems_to_keep = 3
best_poems = generate_and_score_poems(num_generated_poems, num_poems_to_keep)


for i, (poem, score) in enumerate(best_poems):
    print(f"Poem {i+1} (Score: {score}):")
    print(poem)

   


# In[ ]:




