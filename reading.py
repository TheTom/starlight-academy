"""Short passages and text-dependent reading checks for Bear."""
import random
from collections import defaultdict
from itertools import combinations
from typing import NamedTuple


class _Check(NamedTuple):
    focus: str
    evidence: int  # Zero-based index of the sentence to revisit after answering.
    prompt: str
    choices: tuple


def _detail(line, prompt, answer, *others):
    return _Check("detail", line, prompt, (answer, *others))


def _order(line, prompt, answer, other, third):
    return _Check("order", line, prompt, (answer, other, third))


def _why(line, prompt, answer, other, third):
    return _Check("why", line, prompt, (answer, other, third))


def _find(line, prompt, *others):
    # All options are real sentences from this story.
    return _Check("line", line, prompt, (line, *others))


def _story(title, skill, words, lines, *checks):
    return dict(title=title, skill=skill, words=words.split(), lines=lines, _checks=checks)


# Keep level order stable. Saved progress uses one-based level numbers.
GUIDED_LEVELS = 8
BRIDGE_LEVELS = 10

STORIES = [
    _story("The Blue Kite", "Long oo as in moon", "moon roof soon", [
        "Kit has a blue kite.",
        "It looks like the moon.",
        "It sails over a roof.",
        "A cat looks up.",
        "Soon the cat jumps!",
    ],
        _detail(0, "What color is the kite?", "Blue", "Red"),
        _detail(1, "What does it look like?", "The moon", "A star"),
        _detail(2, "What does it sail over?", "A roof", "A lake"),
        _detail(3, "Who looks up?", "A cat", "A dog"),
        _detail(4, "What does the cat do next?", "Jumps", "Sleeps"),
        _find(0, "Which line gives the kite’s color?", 4),
        _find(2, "Which line tells where the kite flies?", 1)),

    _story("A Bed for Goose", "Long oo with silent e", "goose choose loose", [
        "Goose needs a bed.",
        "I choose a box.",
        "I put loose hay in it.",
        "Goose peeks in.",
        "She naps on my lap!",
    ],
        _detail(0, "What does Goose need?", "A bed", "A hat"),
        _detail(1, "What do I choose?", "A box", "A bag"),
        _detail(2, "What goes in the box?", "Hay", "Sand"),
        _detail(3, "Who peeks in?", "Goose", "Pup"),
        _detail(4, "Where does Goose nap?", "On my lap", "In the box"),
        _find(1, "Which line tells what I choose?", 4),
        _find(4, "Which line tells where Goose naps?", 2)),

    _story("Game Day", "Long oo in hoop and pool", "hoop pool boot", [
        "June has two hoops.",
        "The red hoop is on the grass.",
        "The blue hoop falls in the pool.",
        "June gets a long stick.",
        "She pulls out a wet boot!",
    ],
        _detail(0, "How many hoops does June have?", "Two", "Three"),
        _detail(1, "Where is the red hoop?", "On the grass", "On a step"),
        _detail(2, "Which hoop falls in the pool?", "The blue one", "The red one"),
        _detail(3, "What does June get?", "A stick", "A net"),
        _detail(4, "What does June pull out?", "A boot", "A sock"),
        _find(1, "Which line tells where the red hoop is?", 2),
        _find(4, "Which line tells what June pulls out?", 3)),

    _story("My Big Box", "Long oo in moon and zoom", "moon boots zoom", [
        "I get a big box.",
        "I paint a red door on it.",
        "My cat hops in.",
        "I put on my boots.",
        "We zoom to the moon!",
    ],
        _detail(0, "Is my box big or small?", "Big", "Small"),
        _detail(1, "What color is the door?", "Red", "Blue"),
        _detail(2, "Who hops in?", "My cat", "My dog"),
        _detail(3, "What do I put on?", "Boots", "A hat"),
        _detail(4, "Where do we go?", "To the moon", "To the park"),
        _find(2, "Which line tells who hops in?", 3),
        _find(4, "Which line tells where we go?", 0)),

    _story("Where Is It?", "Short oo as in book", "look good book", [
        "I look for my book.",
        "A sock is on the rug.",
        "A toy car is by my bed.",
        "My pup is in the tent.",
        "My book is under his chin!",
    ],
        _detail(0, "What do I look for?", "My book", "My ball"),
        _detail(1, "What is on the rug?", "A sock", "A toy car"),
        _detail(2, "Where is the toy car?", "By my bed", "On the rug"),
        _detail(3, "Who is in the tent?", "My pup", "My cat"),
        _detail(4, "Where is the book?", "Under his chin", "Under my bed"),
        _find(1, "Which line tells where the sock is?", 2),
        _find(3, "Which line tells who is in the tent?", 4)),

    _story("A Gift for Ben", "Long and short oo", "boot book look good", [
        "I put a book in a red boot.",
        "A toy car is in a black boot.",
        "Ben tips the black boot.",
        "The car rolls onto the rug.",
        "Ben finds a note in the book.",
        "It says, “Good job, Ben!”",
    ],
        _detail(0, "Which boot has the book?", "The red boot", "The black boot"),
        _detail(1, "What is in the black boot?", "A toy car", "A ball"),
        _detail(2, "Who tips the boot?", "Ben", "Dad"),
        _detail(3, "Where does the car roll?", "Onto the rug", "Onto the bed"),
        _detail(4, "What does Ben find in the book?", "A note", "A map"),
        _detail(5, "What does the note say?", "Good job, Ben!", "Hi, Ben!"),
        _find(2, "Which line tells who tips the boot?", 3),
        _find(4, "Which line tells what Ben finds in the book?", 0)),

    _story("Our Shop", "The sh sound", "shop shells dish ships", [
        "Nell has a shop.",
        "Shells sit on a dish.",
        "Toy ships sit in a box.",
        "Dad picks a ship.",
        "Nell puts it in a bag.",
    ],
        _detail(0, "Who has a shop?", "Nell", "Dad"),
        _detail(1, "What sits on the dish?", "Shells", "Ships"),
        _detail(2, "Where are the ships?", "In a box", "On a dish"),
        _detail(3, "What does Dad pick?", "A ship", "A shell"),
        _detail(4, "Where does Nell put it?", "In a bag", "In a box"),
        _find(2, "Which line tells where the ships are?", 1),
        _find(3, "Which line tells what Dad picks?", 4)),

    _story("At the Park", "The ch sound", "lunch bench chirp chick", [
        "Chip sits on a bench.",
        "He has a bun for lunch.",
        "Chip hears a chirp.",
        "A chick is in the grass.",
        "The chick runs to a hen.",
    ],
        _detail(0, "Where does Chip sit?", "On a bench", "On a log"),
        _detail(1, "What is for lunch?", "A bun", "A pear"),
        _detail(2, "What does Chip hear?", "A chirp", "A bark"),
        _detail(3, "Where is the chick?", "In the grass", "In a nest"),
        _detail(4, "Who does the chick run to?", "A hen", "Chip"),
        _find(1, "Which line tells what Chip eats for lunch?", 0),
        _find(3, "Which line tells where the chick is?", 2)),

    _story("Off We Go", "Quiet th in thin and path", "three path thick thin", [
        "Three kids jog on a path.",
        "Beth has a red flag.",
        "Gus has a green bell.",
        "Lin has a blue hat.",
        "By a thick log, Gus rings his bell.",
        "By a thin tree, Beth lifts her flag.",
        "At the end, Lin tosses her hat.",
    ],
        _detail(1, "What color is the flag?", "Red", "Green", "Blue"),
        _detail(3, "Who has a blue hat?", "Lin", "Beth", "Gus"),
        _detail(4, "Where does Gus ring the bell?",
                "By a log", "By a tree", "At the end of the path"),
        _order(5, "Who goes next after Gus?", "Beth", "Lin", "Gus"),
        _order(6, "What happens last on the path?",
               "A hat goes up", "A flag goes up", "A bell rings"),
        _find(5, "Which line tells you where the flag goes up?", 1, 4),
        _find(2, "Which line tells you the color of the bell?", 3, 4)),

    _story("Our Band", "The ng sound at the end", "ring sing Bing", [
        "Max and I make a band.",
        "I tap a pan with a stick.",
        "Max rings a little bell.",
        "My dog Bing starts to sing!",
        "Max stops, but Bing sings on.",
        "Two taps on my pan make Bing sit.",
    ],
        _detail(1, "What does the child use to tap the pan?", "A stick", "A spoon", "A rock"),
        _detail(2, "What does Max play?", "A bell", "A pan", "A drum"),
        _detail(5, "How many taps make Bing sit?", "Two", "One", "Three"),
        _order(3, "What does Bing do just after the bell rings?",
               "Start to sing", "Sit down", "Run to Max"),
        _why(5, "What makes Bing sit down?",
             "Taps on the pan", "Rings of the bell", "The end of the song"),
        _find(4, "Which line tells who keeps singing?", 2, 3),
        _find(3, "Which line tells what kind of pet Bing is?", 4, 5)),

    _story("Spin It!", "Starting blends sp and st", "spin step stops", [
        "I spin my top on the step.",
        "It stops in a crack.",
        "I try the floor next.",
        "The top bumps into a red block.",
        "Last, I spin the top on a tray.",
        "My cat taps it with one paw.",
        "It spins off the tray!",
    ],
        _detail(1, "Where does the top stop on the step?", "In a crack", "At the edge", "By a shoe"),
        _detail(3, "What does the top hit on the floor?",
                "A red block", "A red ball", "A red cup"),
        _detail(5, "How does the cat tap the top?", "With a paw", "With its nose", "With its tail"),
        _order(2, "Where do I spin it after the step?",
               "On the floor", "On a tray", "On a desk"),
        _why(5, "What sends the top off the tray?",
             "The cat taps it", "It bumps a block", "The tray tips"),
        _find(4, "Which line tells where I spin it last?", 0, 2),
        _find(6, "Which line tells what happens after the tap?", 4, 5)),

    _story("A Secret", "Long a with silent e", "bake cake plate name", [
        "I bake a cake for Kate.",
        "Dad sets it on a green plate.",
        "I add six red dots.",
        "Dad writes Kate’s name on top.",
        "We hide the cake in a box.",
        "Kate spots a crumb on my chin!",
    ],
        _detail(1, "What color is the plate?", "Green", "Red", "White"),
        _detail(2, "How many dots go on the cake?", "Six", "Five", "Seven"),
        _detail(5, "Where does Kate spot a crumb?", "On a chin", "On a plate", "On a box"),
        _order(3, "What goes on the cake right after the dots?",
               "Kate’s name", "A red heart", "A big star"),
        _order(4, "What do they do after Dad writes the name?",
               "Hide the cake", "Set the cake on a plate", "Add the dots"),
        _find(5, "Which line tells what Kate sees?", 3, 4),
        _find(3, "Which line tells who writes on the cake?", 1, 2)),

    _story("Up at Last", "Long i with silent e", "kite ride bikes", [
        "My kite has a long red tail.",
        "Min and I ride our bikes to a hill.",
        "The wind is too weak to lift my kite.",
        "We ride on to the lake.",
        "A gust lifts the kite up high.",
        "It dips and pats Min on the head!",
    ],
        _detail(0, "What is the kite’s tail like?", "Long and red", "Short and red", "Long and blue"),
        _detail(1, "How do the kids get to the hill?",
                "They ride bikes", "They walk", "They take a bus"),
        _detail(5, "What does the kite touch when it dips?", "Min’s head", "Min’s bike", "Min’s hand"),
        _order(3, "Where do the kids go after the hill?",
               "To the lake", "To a field", "Back home"),
        _why(2, "Why do the kids try a new spot?",
             "The wind is too weak", "The wind is too strong", "The hill is too steep"),
        _find(4, "Which line shows the wind is strong enough at last?", 2, 5),
        _find(1, "Which line tells you where the kids try first?", 3, 5)),

    _story("Follow the Clue", "Long o with silent e", "note stone rope nose home", [
        "I find a note under a stone.",
        "It says, “Hop to the oak.”",
        "A rope hangs from a low branch.",
        "I pull the rope and a bag drops.",
        "A red clown nose rolls out of the bag.",
        "I put it on and hop home.",
    ],
        _detail(0, "Where is the note?", "Under a stone", "In a bag", "On a branch"),
        _detail(1, "How does the note say to get to the oak?", "Hop", "Run", "Skip"),
        _detail(4, "What rolls out of the bag?", "A clown nose", "A red ball", "A toy wheel"),
        _order(2, "What does the child spot at the oak before the bag drops?",
               "A rope", "A nose", "A note"),
        _why(3, "Why does the bag drop?",
             "The child pulls the rope", "The rope snaps", "The wind shakes the branch"),
        _find(5, "Which line shows the child wears the prize?", 1, 4),
        _find(3, "Which line shows what the rope does?", 2, 4)),

    _story("A Tiny Guest", "Long e spelled ee", "seeds green bee tree feet", [
        "I plant three seeds in a green pot.",
        "A bee lands on my sleeve.",
        "I stand still as a tree.",
        "The bee flies to a red cup.",
        "I see gold dust on its feet.",
        "Then it lands on my knee!",
    ],
        _detail(0, "How many seeds go in the pot?", "Three", "Two", "Four"),
        _detail(3, "What color is the cup?", "Red", "Green", "Gold"),
        _detail(4, "Where does the child see gold dust?", "On the bee’s feet", "On the cup", "On a sleeve"),
        _order(1, "Where does the bee land first?",
               "On a sleeve", "On a knee", "On a cup"),
        _order(2, "What does the child do just after the bee lands?",
               "Stand still", "Plant the seeds", "Look at the bee’s feet"),
        _find(5, "Which line shows the bee comes back to the child?", 1, 3),
        _find(2, "Which line shows the child is trying not to move?", 0, 4)),

    _story("On Our Way", "Long a spelled ai and ay", "Jay wait train rain play", [
        "Jay and I wait for a train.",
        "Rain drums on the gray roof.",
        "A red train zips by first.",
        "Jay waves at a blue train next.",
        "At last a green train stops for us.",
        "Jay and I play cards on the way.",
    ],
        _detail(1, "Where does the rain make a sound?", "On the roof", "On the track", "On a seat"),
        _detail(3, "Which train does Jay wave at?", "The blue one", "The green one", "The red one"),
        _detail(5, "What do the kids play on the trip?", "Cards", "A word game", "A board game"),
        _order(2, "What color is the first train the kids see?", "Red", "Blue", "Green"),
        _order(4, "Which train comes right after the blue train?", "The green one", "The red one", "A gray one"),
        _find(4, "Which line shows the kids can get on a train now?", 2, 3),
        _find(5, "Which line shows the kids have started their trip?", 0, 4)),

    _story("The Pond Race", "Long o spelled oa", "float boat goat coat", [
        "I float my boat on the pond.",
        "Kim sets a leaf on the water.",
        "A goat tugs at my coat.",
        "I turn to look at the goat.",
        "My boat gets stuck on a rock.",
        "Kim’s leaf floats past it and wins!",
    ],
        _detail(1, "What does Kim put on the pond?", "A leaf", "A boat", "A twig"),
        _detail(2, "What does the goat tug on?", "A coat", "A hat", "A bag"),
        _detail(4, "What holds the boat still?", "A rock", "A stick", "A leaf"),
        _order(3, "What does the child do as soon as the goat tugs?",
               "Turn to look", "Put the boat in", "Look for the leaf"),
        _why(4, "Why can the leaf pass the boat?",
             "The boat is stuck", "The goat bumps the boat", "The wind blows the boat back"),
        _find(5, "Which line tells you who wins the race?", 1, 4),
        _find(2, "Which line shows why the child turns around?", 3, 4)),

    _story("The Last Stop", "Long vowels with silent e and ee", "gate tree note kites", [
        "Dad draws a map on a paper bag.",
        "A star marks the start at our gate.",
        "I cross the yard to a tall tree.",
        "The next mark sends me to the shed.",
        "I look under a blue pail.",
        "A note tells me to turn around.",
        "Dad is there with two kites!",
    ],
        _detail(0, "What does Dad draw the map on?", "A paper bag", "A box", "A card"),
        _detail(1, "What marks the start?", "A star", "A dot", "A kite"),
        _detail(6, "What does Dad have at the end?", "Two kites", "Two maps", "Two notes"),
        _order(3, "Where does the map send the child after the tree?",
               "To the shed", "To the gate", "To the porch"),
        _why(5, "Why does the child turn around?",
             "A note says to", "Dad calls out", "The map points back"),
        _find(4, "Which line tells you where the child looks for the last clue?", 3, 5),
        _find(1, "Which line tells you where the hunt begins?", 2, 3)),
]


_HINTS = {
    "detail": "Look for a word from the question. Read the whole sentence around it.",
    "order": "Follow the story with your finger. Tell what came first and what came next.",
    "why": "Read the part where things change. What made that happen?",
    "line": "Read each line. Which one gives you the clue you need?",
}


def _pick(checks, attempts, size, guided):
    """Keep a mix of skills while bringing back misses until two clean recalls."""
    priority = {}
    for check in checks:
        recent = attempts[check.prompt]
        priority[check] = 0 if recent[:2] == [True, True] else recent.count(False)

    def score(group):
        skills = {c.focus for c in group}
        if guided:
            # Keep the first rounds literal even on retries. A single matching
            # task comes last, after the child has worked through the details.
            balanced = size > 1 and sum(c.focus == "line" for c in group) == 1
        else:
            balanced = {"detail", "line"} <= skills and bool(skills & {"order", "why"})
        return (balanced, sum(priority[c] for c in group), len({c.evidence for c in group}),
                sum(not attempts[c.prompt] for c in group))

    # Choose across the whole round so one question needn't give away the next.
    groups = list(combinations(checks, size))
    random.shuffle(groups)
    picked = list(max(groups, key=score))
    if guided:
        picked.sort(key=lambda c: (c.focus == "line", c.evidence))
    else:
        random.shuffle(picked)
    return picked


def questions(level, history, count):
    """Build a round with fresh options from the current text, never a saved answer."""
    if not 1 <= level <= len(STORIES):
        raise ValueError("Unknown reading level")
    story = STORIES[level - 1]
    literal = level <= GUIDED_LEVELS
    guided = level <= BRIDGE_LEVELS
    attempts = defaultdict(list)
    for event in history:  # Most recent first, as in the other practice tracks.
        question = event["question"]
        if question.get("level") == level and question.get("kind") == "reading":
            recent = attempts[question["prompt"]]
            if len(recent) < 8:
                recent.append(event["correct"])

    result = []
    while len(result) < count:
        checks = story["_checks"]
        for check in _pick(checks, attempts, min(count - len(result), len(checks)), literal):
            find_line = check.focus == "line"
            choices = [story["lines"][i] for i in check.choices] if find_line else list(check.choices)
            answer = choices[0]
            # Introduce sequence and cause before adding a third choice.
            if guided and len(choices) > 2:
                choices = [answer, random.choice(choices[1:])]
            random.shuffle(choices)
            # Copy just the reading material. The checks belong on the server.
            passage = dict(title=story["title"], words=story["words"][:], lines=story["lines"][:])
            hint = _HINTS[check.focus]
            if literal:
                hint = "Read both lines. Which one tells you?" if find_line else "Look back. Read one line at a time."
            result.append(dict(kind="reading", level=level, skill=story["skill"], story=passage,
                               prompt=check.prompt, choices=choices, answer=answer,
                               hint=hint, evidence=check.evidence, findLine=find_line, guided=guided))
    return result
