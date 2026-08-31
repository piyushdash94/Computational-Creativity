from mido import MidiFile, MidiTrack, Message
import os

def tokens_to_midi(tokens, output_path='output.mid', tempo=500000):
    midi = MidiFile()
    track = MidiTrack()
    midi.tracks.append(track)

    track.append(Message('program_change', program=0, time=0))

    for token in tokens:
        # Ensure the token is within a valid MIDI note range (0 to 127)
        note = max(0, min(int(token), 127))
        track.append(Message('note_on', note=note, velocity=64, time=0))
        track.append(Message('note_off', note=note, velocity=64, time=480))

    midi.save(output_path)

def main():
    txt_folder_path = "./"
    midi_output_folder = "./output/"

    if not os.path.exists(midi_output_folder):
        os.makedirs(midi_output_folder)

    for txt_file in os.listdir(txt_folder_path):
        if txt_file.endswith('.txt'):
            txt_file_path = os.path.join(txt_folder_path, txt_file)

            with open(txt_file_path, 'r') as file:
                tokens = file.read().split()

            output_midi_path = os.path.join(midi_output_folder, txt_file.split('.')[0] + '_reconstructed.mid')
            tokens_to_midi(tokens, output_path=output_midi_path)

if __name__ == "__main__":
    main()
