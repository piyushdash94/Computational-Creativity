import mido
import os

def midi_to_tokens(midi_file_path):
    midi = mido.MidiFile(midi_file_path)
    tokens = []

    for track in midi.tracks:
        for msg in track:
            if msg.type == 'note_on':
                tokens.append(str(msg.note))

    return tokens

def generate_continuations(tokens, n=10):
    continuations = []

    for i in range(len(tokens) - n + 1):
        continuation = tokens[i:i+n]
        continuations.append(continuation)

    return continuations

def save_tokens_to_txt(tokens, output_path):
    with open(output_path, 'w') as file:
        file.write(" ".join(tokens))

def main():
    midi_folder_path = "./"
    txt_output_folder = "./"

    if not os.path.exists(txt_output_folder):
        os.makedirs(txt_output_folder)

    for midi_file in os.listdir(midi_folder_path):
        if midi_file.endswith('.mid'):
            midi_file_path = os.path.join(midi_folder_path, midi_file)
            tokens = midi_to_tokens(midi_file_path)

            
            txt_output_path = os.path.join(txt_output_folder, midi_file.split('.')[0] + '.txt')
            save_tokens_to_txt(tokens, txt_output_path)

            n_continuations = 10
            continuations = generate_continuations(tokens, n_continuations)

            print(f"\nGenerated Continuations for {midi_file} (next {n_continuations} tokens):")
            for continuation in continuations:
                print(continuation)

if __name__ == "__main__":
    main()