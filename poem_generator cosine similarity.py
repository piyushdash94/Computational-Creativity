import spacy
import random
from sklearn.metrics.pairwise import cosine_similarity
import language_tool_python

# Load spaCy model
nlp = spacy.load("en_core_web_sm")

tool = language_tool_python.LanguageTool('en-US')

# Step 1: Preprocess and analyze the inspiring set of poems
def analyze_inspiring_set(poems):
    analyzed_poems = [nlp(poem) for poem in poems]
    return analyzed_poems

# Step 2: Create a vocabulary and word embeddings
def create_vocab_and_embeddings(analyzed_poems):
    vocabulary = set()
    word_embeddings = {}
    for poem in analyzed_poems:
        for word in poem:
            if not word.is_stop and not word.is_punct:
                vocabulary.add(word.text)
                word_embeddings[word.text] = word.vector
    return vocabulary, word_embeddings

# Step 3: Generate poems with context and semantic similarity
def generate_poem(vocabulary, word_embeddings, analyzed_poems):
    poem_length = random.randint(5, 10)
    poem = []
    current_word = random.choice(list(vocabulary))
    for _ in range(poem_length):
        poem.append(current_word)
        # Choose the next word based on the context and semantic similarity in the inspiring set
        next_word = select_next_word(current_word, analyzed_poems, vocabulary, word_embeddings)
        current_word = next_word
    return " ".join(poem)

# Function to select the next word based on context and semantic similarity
def select_next_word(current_word, analyzed_poems, vocabulary, word_embeddings):
    context_words = []
    for poem in analyzed_poems:
        for i, word in enumerate(poem[:-1]):
            if word.text == current_word and poem[i + 1].text in vocabulary:
                context_words.append(poem[i + 1].text)
    if context_words:
        # Calculate cosine similarities for all context words
        current_embedding = word_embeddings.get(current_word, None)
        if current_embedding is not None:
            context_embeddings = [word_embeddings.get(word, None) for word in context_words]
            non_empty_context_embeddings = [emb for emb in context_embeddings if emb is not None]
            if non_empty_context_embeddings:
                # Calculate cosine similarities for all context embeddings
                similarities = cosine_similarity([current_embedding], non_empty_context_embeddings)[0]
                # Find the index of the most similar embedding
                most_similar_idx = similarities.argmax()
                most_similar_word = context_words[most_similar_idx]
                return most_similar_word

    # If no similar word found, choose randomly
    return random.choice(list(vocabulary))

# Function to check and correct grammar
def correct_grammar(poem_text):
    corrected_text = tool.correct(poem_text)
    return corrected_text

# Main program
if __name__ == "__main__":
    # Step 1: Read the inspiring set from a text file
    inspiring_set = []
    with open(r"C:\Users\asus\Desktop\CC Poem Generator\Romance Inspiring Set.txt") as file:
        for line in file:
            inspiring_set.append(line.strip())

    analyzed_poems = analyze_inspiring_set(inspiring_set)

    # Step 2: Create vocabulary and word embeddings
    vocabulary, word_embeddings = create_vocab_and_embeddings(analyzed_poems)

    # Step 3: Generate poems with context and semantic similarity
    for _ in range(5):  # Generate 5 poems as an example
        poem = generate_poem(vocabulary, word_embeddings, analyzed_poems)
        corrected_poem = correct_grammar(poem)
        print(corrected_poem)






#r"C:\Users\asus\Desktop\CC Poem Generator\Romance Inspiring Set.txt"