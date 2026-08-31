from random import choice

adjective = ['WHISPERING', 'FORGOTTEN', 'ETHEREAL', 'ANCIENT', 'FADING', 'SERENE', 'MYSTERIOUS', 'ENCHANTED', 'LUMINOUS', 'SILENT']
object_type = ['GARDEN', 'CASTLE', 'CAVE', 'MIRROR', 'FOREST', 'MEADOW', 'RIVER', 'TEMPLE', 'MANSION', 'BRIDGE']
element = ['FIRE', 'WATER', 'EARTH', 'AIR', 'ICE', 'LIGHT', 'SHADOW', 'STONE', 'FLORA', 'FAUNA']
condition = ['ABANDONED', 'TIMELESS', 'HAUNTED', 'FORGIVEN', 'DREAMING', 'AWAKENED', 'FORSAKEN', 'CELESTIAL', 'ETERNAL', 'LOST']
activity = ['DANCING', 'SINGING', 'WHISPERING', 'REMEMBERING', 'MEDITATING', 'WANDERING', 'SOARING', 'MOURNING', 'CELEBRATING', 'FORGETTING']

print('')
print('A ' + choice(adjective) + ' ' + choice(object_type))
print('      ' + 'BY THE ' + choice(element))
print('            IN ' + choice(condition) + ' STILLNESS')
print('                  ' + 'WHERE ' + choice(activity) + ' ECHOES')
print('')