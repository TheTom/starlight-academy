"""Independent letter work and optional spoken dictation for the Reading tab."""
from collections import defaultdict
import random
import string

LETTERS = string.ascii_lowercase
GROUPS = ('bdpq', 'mnuw', 'iltfj', 'cesoz', 'hkr', 'agqy', 'vxw')
DRILLS = [
    ('Find the lowercase letter', 'Match a capital to its little partner.', 'letters'),
    ('Find the capital', 'Match a lowercase letter to its capital.', 'letters'),
    ('Look closely', 'Tell b, d, p and q apart in both directions.', 'letters'),
    ('Letter detectives', 'Look for tiny differences in similar shapes.', 'letters'),
    ('Double l', 'Look for words that end in double l.', 'spelling'),
    ('Double f and s', 'Practice words ending in ff or ss.', 'spelling'),
    ('One letter is enough', 'Practice short words with a single ending.', 'spelling'),
    ('Listen to the last sound', 'Is the last sound s or z?', 'spelling'),
    ('Long oo', 'Find the long oo sound in the middle of a word.', 'spelling'),
    ('Long oo and more', 'Compare the endings of long oo words.', 'spelling'),
    ('Spelling mix', 'Review all the spelling groups.', 'spelling'),
]

# Each row is the correct spelling, two distractors and a sentence.
# Each group of five corresponds to a spelling drill, in the order above.
CARDS = [
    ('bell', 'bel', 'belle', 'Ring the little brass ___.'),
    ('ball', 'bal', 'bawl', 'Can you catch the red ___?'),
    ('hill', 'hil', 'hille', 'Our sled slid down the ___.'),
    ('well', 'wel', 'welle', 'We got water from the ___.'),
    ('shell', 'shel', 'shill', 'A snail carries its ___ on its back.'),

    ('puff', 'puf', 'puph', 'I blew out the candle with one ___.'),
    ('dress', 'dres', 'driss', 'My doll wears a blue ___.'),
    ('sniff', 'snif', 'sneff', 'The dog likes to ___ the grass.'),
    ('mess', 'mes', 'miss', 'The spilled paint made a ___.'),
    ('cliff', 'clif', 'cleff', 'Waves hit the rocks below the ___.'),

    ('if', 'iff', 'ef', 'We can skate ___ the pond freezes.'),
    ('gas', 'gass', 'ges', 'Our car needs more ___ in its tank.'),
    ('yes', 'yess', 'yis', 'Nod your head to say ___.'),
    ('this', 'thiss', 'thes', 'Do you like ___ song?'),
    ('bus', 'buss', 'bas', 'I ride the yellow ___ to school.'),

    ('has', 'hass', 'haz', 'A cat ___ four paws.'),
    ('was', 'wass', 'waz', 'Yesterday it ___ cold.'),
    ('is', 'iss', 'iz', 'The sky ___ blue.'),
    ('us', 'uss', 'os', 'Come play with ___.'),
    ('fuzz', 'fuz', 'fuss', 'A peach has soft ___ on its skin.'),

    ('moon', 'mon', 'mun', 'The ___ shines at night.'),
    ('food', 'fod', 'fud', 'We put ___ in the dog bowl.'),
    ('boots', 'bots', 'buts', 'I wear warm ___ in the snow.'),
    ('room', 'rom', 'rum', 'I keep my toys in my ___.'),
    ('broom', 'brom', 'brum', 'Sweep the floor with a ___.'),

    ('goose', 'goos', 'gouse', 'A white ___ honks at the pond.'),
    ('loose', 'lose', 'loos', 'My ___ tooth wiggles.'),
    ('choose', 'chose', 'choos', 'You can ___ a book to read.'),
    ('spoon', 'spon', 'spun', 'I stir my soup with a ___.'),
    ('tooth', 'toth', 'tuth', 'The shark lost a sharp ___.'),
]


def drills():
    return [dict(id=i, title=title, skill=skill, group=group)
            for i, (title, skill, group) in enumerate(DRILLS, 1)]


def _select(pool, history, count):
    # Rotate through the whole set, bringing misses back for two successful recalls.
    recent = defaultdict(list)
    for event in history:
        key = event['question']['answer']
        recent[key].append(event['correct'])
    pool = list(pool)
    random.shuffle(pool)

    def priority(key):
        results = recent[key]
        return (0 if results[:2] == [True, True] else results[:6].count(False), -len(results))

    return sorted(pool, key=priority, reverse=True)[:count]


def questions(drill, history, count):
    title, _, group = DRILLS[drill - 1]
    result = []
    if group == 'spelling':
        start = (drill - 5) * 5
        cards = CARDS if drill == len(DRILLS) else CARDS[start:start + 5]
        words = {card[0]: card for card in cards}
        past = [e for e in history if 'dictation' in e['question']]
        for word in _select(words, past, count):
            *choices, sentence = words[word]
            random.shuffle(choices)
            spoken = sentence.replace('___', word)
            result.append(dict(kind='reading', drill=drill, skill=title, prompt=sentence,
                               dictation=f'{word}. {spoken} {word}.', choices=choices,
                               answer=word, hint='Say the word slowly. Look closely at the ending.'))
        return result

    letters = 'bdpq' if drill == 3 else LETTERS if drill < 4 else ''.join(dict.fromkeys(''.join(GROUPS[1:])))
    pool = [ch for letter in letters for ch in (letter, letter.upper())
            if drill > 2 or ch.isupper() == (drill == 2)]
    past = [e for e in history if e['question'].get('drill') == drill]
    for target in _select(pool, past, count):
        letter = target.lower()
        family = next((g for g in GROUPS if letter in g), LETTERS)
        others = random.sample(family.replace(letter, ''), 2)
        choices = [target] + [s.upper() if target.isupper() else s for s in others]
        random.shuffle(choices)
        case = 'capital' if target.isupper() else 'lowercase'
        result.append(dict(kind='reading', drill=drill, skill=title, letter=target.swapcase(),
                           prompt=f'Which {case} letter goes with {target.swapcase()}?',
                           choices=choices, answer=target,
                           hint='Look at the tall lines and curves. Say the letter name.'))
    return result
