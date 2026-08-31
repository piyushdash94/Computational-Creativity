import markovify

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

def main():
    markov_model = create_markov_model(text_file)
    bars = []
    last_words = set()
    poem_length = len(open(text_file, encoding='utf-8').readlines())

    count = 0
    while len(bars) < max_length and count < poem_length * 2:
        bar = markov_model.make_sentence(max_overlap_ratio=0.49, tries=10)
        if bar and count_syllables(bar) < 1:
            last_word = bar.split()[-1].rstrip("!.?,")

            if bar not in bars and last_words.count(last_word) < 3:
                bars.append(bar)
                last_words.add(last_word)
                count += 1

    poem = '\n'.join(bars)

    with open("output.txt", "w") as file:
        file.write(poem)

    with open("output.txt", "r") as output:
        print(output.read())

if __name__ == "__main__":
    main()
