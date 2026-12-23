"""Starlight's local lesson catalog and adaptive practice.

There is no student state in this module. The server supplies the current
frontier and attempt history for this child and subject.
"""
import random
import string
import time
from collections import Counter, defaultdict
from copy import deepcopy
from functools import partial


def _question(prompt, answer, hint, **extra):
    return dict(prompt=prompt, answer=str(answer), hint=hint, **extra)


def _count(low, high):
    n = random.randint(low, high)
    return _question("How many stars?", n, "Count each star once. A full row has five.",
                     visual=dict(type="count", n=n))


def _neighbor(top, step):
    n = random.randint(1, top) if step == -1 else random.randint(0, top - 1)
    position = "before" if step == -1 else "after"
    motion = "back" if step == -1 else "forward"
    return _question(f"What comes {position} {n}?", n + step,
                     f"Start at {n}. Count {motion} one step.")


def _compare(low, high, biggest):
    numbers = random.sample(range(low, high + 1), 3)
    label = "biggest" if biggest else "smallest"
    hint = "last" if biggest else "first"
    return _question(f"Which number is {label}?", (max if biggest else min)(numbers),
                     f"Count up. Which of these numbers do you say {hint}?",
                     choices=list(map(str, numbers)))


def _bond(whole, zero=False):
    left = random.randint(0 if zero else 1, whole if zero else whole - 1)
    return _question(f"{left} + ? = {whole}", whole - left,
                     f"Count up from {left} to {whole}. How many steps did you take?",
                     visual=dict(type="bond", whole=whole, left=left, right=None))


def _addition_hint(a, b):
    if not a or not b:
        return "Adding zero keeps a number the same."
    if a == b:
        return f"Picture two equal groups of {a}. Count both groups."
    if a + b <= 10:
        return f"Start at {max(a, b)}. Count up {min(a, b)} more."
    gap = 10 - a % 10
    if gap < b % 10:
        return f"Move {gap} from {b} to {a} to make {a + gap}. Then add {b - gap}."
    if a % 100 // 10 + b % 100 // 10 >= 10:
        return "Add ones, then tens. Trade ten tens for one hundred."
    if gap == b % 10:
        return "Pair up the ones to make a new ten. Then add the tens."
    if a % 10 == b % 10 == 0:
        return "Count in groups of ten, then put the zero back."
    if b <= 9:
        return f"Start at {a}. Count on {b} more."
    return "Line up the digits. Add ones first, then tens, then hundreds."


def _subtraction_hint(a, b):
    if b == 0:
        return "When you take away nothing, the amount stays the same."
    if a <= 10:
        return f"Start at {a}. Count back {b} steps."
    if b <= 9 and a % 10 and b > a % 10:
        n = a % 10
        return f"Take away {n} to reach {a - n}. Now take away {b - n} more."
    if a % 10 < b % 10:
        if a // 10 % 10 == 0:
            return "Trade a hundred for ten tens. Then trade one ten for ten ones."
        return f"Trade a ten for ten ones. Start with {a % 10 + 10} − {b % 10}."
    if a % 100 < b % 100:
        return "Subtract the ones. Trade a hundred for ten tens to subtract the tens."
    if b <= 9:
        return f"Count back {b} steps from {a}."
    return "Subtract the ones first. Then subtract the tens and hundreds."


def _calc(a, b, minus=False, dots=False):
    sign = "−" if minus else "+"
    hint = (_subtraction_hint if minus else _addition_hint)(a, b)
    item = _question(f"{a} {sign} {b}", a - b if minus else a + b, hint)
    if dots:
        item["visual"] = dict(type="subtract" if minus else "add", a=a, b=b)
        item["hint"] = ("Count only the stars that are left." if minus
                        else "Count all the stars in both groups.")
    return item


def _small(top, minus=False, dots=False, max_step=None):
    """Sample uniformly over facts to avoid over-representing tiny sums or zeros."""
    whole, part = random.choice([
        (whole, part)
        for whole in range(1, top + 1)
        for part in range(1, min(whole, max_step or top) + 1)
        if minus or part < whole
    ])
    return _calc(whole if minus else whole - part, part, minus, dots)


def _double(top, dots=False):
    n = random.randint(1, top)
    return _calc(n, n, dots=dots)


def _bridge(minus=False, two_digits=False):
    # Neither part is 10. The ones always cross a ten.
    a = random.randint(2, 9)
    b = random.randint(11 - a, 9)
    if two_digits:
        a += 10 * random.randint(1, 8)
    return _calc(a + b if minus else a, b, minus)


def _multi(digits, minus=False, regroup=False):
    """Generate inverse pairs with controlled regrouping, always within 99/999."""
    a = b = carry = 0
    for place in range(digits):
        last = place == digits - 1
        if place == 0 and regroup:
            x = random.randint(1, 9)
            y = random.randint(10 - x, 9)
        else:
            minimum = 1 if last else 0
            limit = 9 - carry if last or not regroup else 9
            x = random.randint(minimum, limit - minimum)
            y = random.randint(minimum, limit - x if last or not regroup else 9)
        a += x * 10**place
        b += y * 10**place
        carry = (x + y + carry) // 10
    return _calc(a + b if minus else a, b, minus)


def _place(digits):
    n = random.randint(10**(digits - 1), 10**digits - 1)
    index = random.randrange(digits)
    label = ("ones", "tens", "hundreds")[index]
    hint = ("on the far right", "second from the right", "third from the right")[index]
    return _question(f"What is the {label} digit in {n}?", n // 10**index % 10,
                     f"Find the digit {hint}.")


def _story(low, high):
    name = random.choice(("Sam", "Lily", "Jo", "Ben", "Anna", "Mia"))
    noun = random.choice(("star", "shell", "bell", "bead", "card", "book"))
    whole = random.randint(low, high)
    minimum = 1 if low < 10 else low // 2
    left = random.randint(minimum, whole - minimum)
    right = whole - left
    if random.choice((True, False)):
        prompt = f"{name} has {left} {noun}{'s' if left != 1 else ''} and gets {right} more. How many now?"
        return _question(prompt, whole, "Put both parts together to find the whole.",
                         visual=dict(type="bar", whole=None, left=left, right=right))
    prompt = f"{name} has {whole} {noun}s and gives away {left}. How many are left?"
    return _question(prompt, right, "Start with the whole. Take away the part given away.",
                     visual=dict(type="bar", whole=whole, left=left, right=None))


def _mix(*generators):
    return lambda: random.choice(generators)()


def _tens():
    a = random.randint(1, 8) * 10
    b = random.randint(1, 9 - a // 10) * 10
    return random.choice((_calc(a + b, b, True), _calc(a, b)))


def _jumps():
    a = random.randint(200, 899)
    return _calc(a, random.choice((10, 100)), random.choice((True, False)))


def _teen(minus=False):
    b = random.randint(1, 9)
    return _calc(10 + b, 10, True, True) if minus else _calc(10, b, False, True)


def _ones(minus=False):
    a = random.randint(1, 9) * 10 + random.randint(0, 8)
    b = random.randint(1, 9 - a % 10)
    return _calc(a + b if minus else a, b, minus)


def _zero():
    return _calc(random.randint(1, 10), 0, random.choice((True, False)))


def _next_ten():
    base = random.randint(1, 9) * 10
    n = random.randint(base + 1, base + 9)
    return _question(f"{n} + ? = {base + 10}", base + 10 - n,
                     f"How many more ones does {n % 10} need to make ten?")


def _across_zeros():
    whole = random.randint(2, 9) * 100
    return _calc(whole, random.randint(1, whole // 10 - 1) * 10 + random.randint(1, 9), True)


def _facts(top, dots=False):
    return _mix(partial(_small, top, False, dots), partial(_small, top, True, dots))


# Title, skill (also shown on the parent report), prompt generator.
MATH = {
    "bear": [
        ("Count the stars", "Counting to 5", partial(_count, 1, 5)),
        ("More stars", "Counting to 10", partial(_count, 6, 10)),
        ("One step up", "One more to 5", partial(_neighbor, 5, 1)),
        ("One step back", "One less to 5", partial(_neighbor, 5, -1)),
        ("Snow steps", "One more to 10", partial(_neighbor, 10, 1)),
        ("Down the hill", "One less to 10", partial(_neighbor, 10, -1)),
        ("Big snowballs", "Largest number to 10", partial(_compare, 0, 10, True)),
        ("Tiny snowballs", "Smallest number to 10", partial(_compare, 0, 10, False)),
        ("Join the stars", "Addition to 5", partial(_small, 5, False, True)),
        ("Take some away", "Subtraction to 5", partial(_small, 5, True, True)),
        ("High five", "Number bonds to 5", partial(_bond, 5, True)),
        ("Little stories", "Story sums to 5", partial(_story, 3, 5)),
        ("Meet zero", "Adding and subtracting zero", _zero),
        ("Twin stars", "Doubles to 10", partial(_double, 5, True)),
        ("Hop forward", "Adding 1 or 2", partial(_small, 10, False, True, 2)),
        ("Hop back", "Subtracting 1 or 2", partial(_small, 10, True, True, 2)),
        ("Gather stars", "Addition to 10", partial(_small, 10, False, True)),
        ("Stars at dawn", "Subtraction to 10", partial(_small, 10, True, True)),
        ("Make ten", "Number bonds to 10", partial(_bond, 10, True)),
        ("Story trail", "Story sums to 10", partial(_story, 6, 10)),
        ("Up and down", "Mixed facts to 10", _facts(10)),
        ("Fifteen lights", "Counting to 15", partial(_count, 11, 15)),
        ("Starry skies", "Counting to 20", partial(_count, 16, 20)),
        ("Ten and some", "Building teen numbers", _teen),
        ("Find the extra", "Taking away ten", partial(_teen, True)),
        ("Next door", "Neighbors to 20", _mix(partial(_neighbor, 20, 1), partial(_neighbor, 20, -1))),
        ("Choose a hill", "Comparing to 20", _mix(partial(_compare, 1, 20, True), partial(_compare, 1, 20, False))),
        ("Double up", "Doubles to 20", partial(_double, 10, True)),
        ("Bright stories", "Story sums to 20", partial(_story, 11, 20)),
        ("Star explorer", "Mixed facts to 20", _facts(20, True)),
    ],
    "fox": [
        ("Little sums", "Addition to 10", partial(_small, 10)),
        ("Snow melts", "Subtraction to 10", partial(_small, 10, True)),
        ("Make ten", "Number bonds to 10", partial(_bond, 10)),
        ("Twin lights", "Doubles to 20", partial(_double, 10)),
        ("Over the bridge", "Adding across 10", _bridge),
        ("Back across", "Subtracting across 10", partial(_bridge, True)),
        ("Fact flurry", "Mixed facts to 20", _facts(20)),
        ("Missing pieces", "Missing addends to 20", lambda: _bond(random.randint(11, 20))),
        ("Forest tales", "Story sums to 20", partial(_story, 11, 20)),
        ("Tens and ones", "Tens and ones digits", partial(_place, 2)),
        ("Tens trail", "Adding and subtracting tens", _tens),
        ("Climb a little", "Adding ones within a ten", _ones),
        ("Step down", "Taking away ones within a ten", partial(_ones, True)),
        ("Next ten", "Making multiples of 10", _next_ten),
        ("Leap ahead", "Adding ones across a ten", partial(_bridge, False, True)),
        ("Leap back", "Subtracting ones across a ten", partial(_bridge, True, True)),
        ("Pair the digits", "Two-digit addition", partial(_multi, 2)),
        ("Two trails", "Two-digit subtraction", partial(_multi, 2, True)),
        ("Trade for a ten", "Two-digit regrouping (+)", partial(_multi, 2, False, True)),
        ("Trade for ones", "Two-digit regrouping (−)", partial(_multi, 2, True, True)),
        ("Village tales", "Two-digit story sums", partial(_story, 30, 99)),
        ("Hundreds hill", "Hundreds, tens and ones", partial(_place, 3)),
        ("Big jumps", "Mental jumps of 10 or 100", _jumps),
        ("Stack the lights", "Three-digit addition", partial(_multi, 3)),
        ("Across the valley", "Three-digit subtraction", partial(_multi, 3, True)),
        ("Trading post", "Three-digit regrouping (+)", partial(_multi, 3, False, True)),
        ("Mountain pass", "Three-digit regrouping (−)", partial(_multi, 3, True, True)),
        ("Zero crossing", "Subtracting across zeros", _across_zeros),
        ("Mountain tales", "Three-digit story sums", partial(_story, 250, 999)),
        ("Summit star", "Mixed three-digit facts", _mix(partial(_multi, 3, False, True), partial(_multi, 3, True, True))),
    ],
}


def _keys(title, skill, hint, targets):
    """Use | between targets when a target itself contains spaces."""
    options = targets.split("|") if "|" in targets else targets.split()

    def practice():
        target = random.choice(options)
        return _question(target, target, hint)

    return title, skill, practice


HOME = "Rest your pointer fingers on the little bumps on F and J."
SPACE = "Tap the long space bar once with a thumb between words."
SHIFT = "Hold Shift with one pinky while you tap a capital letter."
WORDS = "Look one letter ahead. Let each finger come back to its home."
TYPING = {
    "bear": [
        _keys("Bumpy keys", "F and J", HOME, "f j ff jj fj jf"),
        _keys("Middle fingers", "D and K", "Put your middle fingers on D and K.", "d k dd kk dk kd"),
        _keys("Four friends", "F J D K", HOME, "fd df kj jk dj fk jf kd"),
        _keys("Ring fingers", "S and L", "Your ring fingers rest on S and L.", "s l ss ll sl ls"),
        _keys("Little finger", "A key", "Tap A with your left pinky.", "a aa ad as da sa al la"),
        _keys("Home row", "Home keys", HOME, "dad sad add lad ask all fall"),
        _keys("Reach in", "G and H", "Move your pointer fingers in for G and H.", "g h gh hg ha had has gas"),
        _keys("Two taps", "Pairs on the home row", HOME, "ah ha as da fa la al ad"),
        _keys("Reach up", "E and I", "Reach up from D for E and from K for I.", "e i ee ii ie ei is if"),
        _keys("Little words", "E and I words", WORDS, "hid did dig fig egg leg see she"),
        _keys("High five", "R and U", "Reach up from F for R and from J for U.", "r u ur ru us red hug rug"),
        _keys("Tiny taps", "T and Y", "Reach up and in with your pointer fingers.", "t y ty yt at it sit yes"),
        _keys("Round keys", "W and O", "Reach up from S for W and from L for O.", "w o wo ow owl dog row low"),
        _keys("Edge keys", "Q and P", "Reach up with your pinkies for Q and P.", "q p qu up pop pup pie"),
        _keys("Top of the hill", "Top and home rows", WORDS, "top toy pot red hat hop wet hot"),
        _keys("Look down", "V and M", "Reach down with your pointer fingers for V and M.", "v m vm mv me mom map vet"),
        _keys("Cool cats", "C key", "Reach down from D with your middle finger for C.", "c cc cat cup cot cow cap"),
        _keys("Cozy nest", "B and N", "Reach down and in with your pointer fingers.", "b n bn nb bat nut bin bun"),
        _keys("Fox tracks", "X and Z", "Reach down from S for X and from A for Z.", "x z xx zz fox box zip zoo"),
        _keys("Forest walk", "Woodland words", WORDS, "bear fox log den leaf nest"),
        _keys("Pets", "Animal words", WORDS, "cat dog hen pet pig fox owl duck"),
        _keys("Snow day", "Winter words", WORDS, "hat ice snow sled bell star tree"),
        _keys("Bright colors", "Color words", WORDS, "red blue tan pink gold gray green"),
        _keys("Space hop", "Space bar", SPACE, "f j|a s|d k|g h|s l|j f|k d"),
        _keys("Small steps", "Two short words", SPACE, "it is|we go|in it|to me|we see|up up"),
        _keys("One pet", "A and a noun", SPACE, "a dog|a cat|a pup|a hen|a pig|a fox"),
        _keys("My things", "My and a noun", SPACE, "my hat|my bag|my bed|my cup|my toy|my box"),
        _keys("I spy", "Short phrases", SPACE, "see it|run up|go in|hop on|sit by|go out"),
        _keys("Star songs", "Winter phrases", SPACE, "one star|big tree|red hat|a gift|soft snow|hot cup"),
        _keys("Key explorer", "Three little words", SPACE, "we can go|it is red|a big dog|a red hat|we can hop|see a cat"),
    ],
    "fox": [
        _keys("Home base", "F and J", HOME, "fj jf ff jj fjf jfj ffjj jjff"),
        _keys("Middle steps", "D and K", "Rest your middle fingers on D and K.", "dk kd df jk fd kj fjdk kjdf dfjk"),
        _keys("Ring the bells", "S and L", "Let your ring fingers rest on S and L.", "sl ls sd kl fl js sdl lkj sdf jkl"),
        _keys("Pinky path", "A and semicolon", "Rest your pinkies on A and the semicolon key.", "a; ;a as l; ;l sad lad fall ask"),
        _keys("Home words", "Home row words", HOME, "dad sad add lad ask fall flask salad"),
        _keys("Middle bridge", "G and H", "Reach sideways from F to G and from J to H.", "glad had has flag glass dash half shall"),
        _keys("Thumb trail", "Space bar", SPACE, "a lad|a flag|dad has|a salad|a glass|a dash"),
        _keys("Reach up", "E and I", "Reach up from D for E and from K for I.", "see seed egg idea hide life field slide"),
        _keys("Red rugs", "R and U", "Reach up from F for R and from J for U.", "rug red rare sure deer fire sugar guide"),
        _keys("Tall trees", "T and Y", "Reach up and in with your pointer fingers.", "tree star yet day try light gift fairy"),
        _keys("Woodland", "W and O", "Reach up from S for W and from L for O.", "owl wood two door world frost grow glow"),
        _keys("Quiet pond", "Q and P", "Reach up with your pinkies for Q and P.", "pie play quiet quilt quite pool paper quest"),
        _keys("Upper trail", "Top and home rows", WORDS, "a white star|a tall tree|the soft glow|a red gift|quiet hills|a gray owl"),
        _keys("Down the hill", "V and M", "Reach down from F for V and from J for M.", "move very merry warm glove love smile moth"),
        _keys("Cozy cabin", "C and comma", "Use the left middle finger for C and the right for comma.", "cold ice scarf carols yes, red, white, quiet,"),
        _keys("Bright night", "B and N", "Reach down and in with your pointer fingers.", "bell barn night blanket robin bread snow born"),
        _keys("Fox tracks", "X and period", "Reach down from S for X and from L for the period.", "fox box six next extra mix. fox. exit."),
        _keys("Zigzag", "Z and alphabet review", "Reach down from A with your pinky for Z.", "zero cozy frozen zebra puzzle breeze zigzag"),
        _keys("Snowy pairs", "Two-word phrases", SPACE, "bright star|fresh snow|hot cocoa|blue scarf|winter sky|soft bells|baby lamb"),
        _keys("Move along", "Three-word phrases", SPACE, "walk with me|a quiet night|a tiny lamb|light the way|read a book|sing for joy"),
        _keys("Counting lights", "Number row", "Reach above the top row. Return to home after each digit.", "12 98 34 76 50 21 43 87 65 10"),
        _keys("Counting gifts", "Digits and words", SPACE, "3 gifts|10 stars|5 candles|2 bells|12 days|4 books|7 songs"),
        _keys("Tall letters", "Capital letters", SHIFT, "Fox Bear Friday Winter July June Sunday"),
        _keys("Good news", "Capitals and spaces", SHIFT, "Good news|Happy New Year|North Star|Dear Fox|Dear Bear|Snow Day"),
        _keys("Full stop", "Short sentences", "Start with a capital. Finish with a period.", "It is cold.|I see a star.|We can sing.|My hat is red.|Snow falls.|I love you."),
        _keys("Take a breath", "Commas", "Tap comma, then add a space.", "Red, green, gold|Joy, hope, love|Yes, I can.|Hi, Fox.|Hi, Bear.|Sing, little bird."),
        _keys("Wonder", "Question marks", "Hold Shift and tap the slash key for a question mark.", "Can we sing?|Is it snowing?|What is it?|Do you see it?|Shall we go?|Who is here?"),
        _keys("Bright morning", "Everyday sentences", WORDS, "I read a good book.|The sun is warm.|We walk to the park.|I help my family.|Let us make bread."),
        _keys("Starlight", "Night sky sentences", WORDS, "A bright star shines.|The moon is full.|We look up.|A cloud drifts by.|Now we see Mars."),
        _keys("Star writer", "Mixed sentences", WORDS, "Can you count 5 stars?|The little lamb is warm.|Look, the sky is bright.|We sing a song of joy.|I see 3 little birds."),
    ],
}
TRACKS = {"math": MATH, "typing": TYPING}


def _table(table):
    rows = random.randint(1, 10)
    if rows > 5:
        noun = "row" if rows == 6 else "rows"
        hint = f"Find 5 rows of {table}. Add {rows - 5} more {noun} of {table}."
    else:
        hint = f"Count by {table}s, once for each row."
    return _question(f"{rows} × {table}", rows * table, hint,
                     visual=dict(type="array", rows=rows, cols=table))


def _multiply():
    n = random.randint(10, 99) if random.choice((True, False)) else random.randint(100, 999)
    factor = random.randint(6, 9)
    if random.randrange(3) == 0:
        groups, objects = random.choice((("boxes", "bells"), ("bags", "beads"),
                                         ("baskets", "apples"), ("trays", "cookies")))
        prompt = f"{n} {groups} hold {factor} {objects} each. How many {objects} in all?"
    else:
        prompt = f"{n} × {factor}"
    hint = f"Multiply the ones by {factor} first. Carry any new tens to the next place."
    return _question(prompt, n * factor, hint, factors=[n, factor])


def _division(remainders):
    divisor = random.randint(6, 9)
    # Deliberately include a zero inside the quotient or in the ones place.
    quotient = random.choice((random.randint(11, 99), random.randint(11, 99),
                              random.randint(101, 109), random.randint(2, 9) * 10))
    remainder = random.randrange(divisor) if remainders else 0
    dividend = quotient * divisor + remainder
    answer = f"{quotient}r{remainder}" if remainders else quotient
    hint = (f"Start with enough digits to fit {divisor}. After that, "
            "write 0 in any place where it does not fit.")
    if remainders:
        hint += f" The leftover must be less than {divisor}."
    return _question(f"{dividend} ÷ {divisor}", answer, hint,
                     visual=dict(type="division", a=dividend, b=divisor))


def _division_fact():
    divisor = random.randint(2, 9)
    quotient = random.randint(1, 10)
    dividend = divisor * quotient
    return _question(f"{dividend} ÷ {divisor}", quotient,
                     f"Use a multiplication fact. How many groups of {divisor} make {dividend}?",
                     visual=dict(type="division", a=dividend, b=divisor))


def _mixed_digits(digits):
    return _multi(digits, minus=random.choice((True, False)), regroup=random.choice((True, False)))


def _fact_drill(minus):
    a, b = random.randrange(10), random.randrange(10)
    return _calc(a + b if minus else a, b, minus)


# Drills are independent of the level trail. Their IDs have a separate
# namespace from level IDs, even when they appear in mixed practice or review.
MATH_DRILLS = [
    ("Addition facts", "Addition to 18", partial(_fact_drill, False)),
    ("Subtraction facts", "Subtraction to 18", partial(_fact_drill, True)),
    ("Two digits", "Two-digit mixed facts", partial(_mixed_digits, 2)),
    ("Three digits", "Three-digit mixed facts", partial(_mixed_digits, 3)),
    *((f"Times {n}", f"Multiplying by {n}", partial(_table, n)) for n in range(6, 10)),
    ("Big products", "Multiplication by 6–9", _multiply),
    ("Long division", "Division by 6–9", partial(_division, False)),
    ("Remainders", "Division with remainders", partial(_division, True)),
    ("Times 2 to 5", "Multiplying by 2–5", lambda: _table(random.randint(2, 5))),
    ("Division facts", "Division by 2–9", _division_fact),
]


def _workbook(page, pair=None):
    """Keep counting data separate from the text so a picture can be replayed."""
    visual = dict(type="workbook", page=page)
    choices = None
    low, high = 1, 10
    if page == 1:
        a = random.randint(3, 9)
        item, other = random.choice([("butterfly", "caterpillar"), ("frog", "leaf"), ("egg", "chick")])
        visual.update(a=a, item=item, other=other)
        answer = a - 1
        choices = [answer, random.choice((a - 2, a, a + 1))]
        random.shuffle(choices)
        prompt = "Which group has one fewer?"
        hint = "Count the top group. Count back one and find that many."
    elif page == 2:
        a = random.randint(2, 10)
        visual.update(a=a, item=random.choice(("truck", "plane", "car")))
        answer = a - 1
        prompt = "Cross out one. How many are left?"
        hint = "Count only the ones without a cross."
    elif page == 3:
        a = random.randint(2, 10)
        visual.update(a=a, item="number")
        answer = a - 1
        prompt = f"What is one less than {a}?"
        hint = "Count up to that number. Which number came just before it?"
    elif page == 4:
        a, b = random.sample(range(2, 11), 2)
        visual.update(a=a, b=b, item=random.choice(("frog", "butterfly", "leaf")))
        answer = max(a, b)
        choices = [a, b]
        prompt = "Which group has more?"
        hint = "Match them in pairs. Find the group with extras."
    elif page == 5:
        answer = random.randint(11, 20)
        visual.update(a=answer, item="cube")
        low, high = 10, 20
        prompt = "How many cubes are there?"
        hint = "Start with ten. Count on for each cube in the next group."
    elif page == 6:
        answer = random.randint(2, 20)
        visual.update(a=answer, item="caterpillar")
        high = 20
        prompt = "Which number is missing?"
        hint = "Find the number before the gap. Count one more."
    elif page == 7:
        answer = random.randint(2, 10)
        a = random.randint(1, answer - 1)
        visual.update(a=a, b=answer - a, item=random.choice(("bird", "crab", "snake")))
        prompt = "How many are there in all?"
        hint = "Count the first group. Keep counting into the next group."
    elif page in (10, 11):
        dots = page == 10
        start, end = (0, 9) if dots else (1, 10)
        a, b = pair or (random.randint(start, end), random.randint(start, end))
        visual.update(a=a, b=b, item="dot" if dots else "cube")
        answer = a + b
        low, high = 2 * start, 2 * end
        if dots:
            prompt = "How many dots are there in all?"
            hint = ("An empty card adds zero. Count any dots you see."
                    if not a or not b else
                    "Tap each dot on the first card. Keep counting on the second card.")
        else:
            prompt = "How many cubes are there in all?"
            hint = (f"The top group has {a}. Follow the arrows, then count on {b} more. "
                    "The total goes below the line.")
    else:
        b = random.randint(1, 9)
        missing = random.choice(("whole", "part"))
        visual.update(a=10, b=b, missing=missing, item=random.choice(("apple", "flower", "chick", "candy")))
        if missing == "whole":
            answer = 10 + b
            low, high = 11, 19
            prompt = "What is the whole?"
            hint = "Start at ten and count on the other part."
        else:
            answer = b
            high = 9
            prompt = "What is the missing part?"
            hint = "Count on from ten to the whole. How many steps did you take?"
    if choices is None:
        nearby = [n for n in range(max(low, answer - 2), min(high, answer + 2) + 1) if n != answer]
        choices = [answer] + random.sample(nearby, 2)
        random.shuffle(choices)
    return _question(prompt, answer, hint, visual=visual, choices=list(map(str, choices)))


BEAR_DRILLS = [
    ("One fewer", "One fewer in pictures", partial(_workbook, 1)),
    ("Drive away", "Taking away one", partial(_workbook, 2)),
    ("One less", "One less to 10", partial(_workbook, 3)),
    ("Which has more?", "Comparing groups to 10", partial(_workbook, 4)),
    ("Count the cubes", "Tens and ones to 20", partial(_workbook, 5)),
    ("Caterpillar trail", "Missing numbers to 20", partial(_workbook, 6)),
    ("Animal friends", "Adding groups to 10", partial(_workbook, 7)),
    ("Ten and more", "Number bonds to 19", partial(_workbook, 8)),
    ("Workbook mix", "Mixed picture practice", lambda: _workbook(random.randint(1, 8))),
    ("Dot card sums", "Adding dots", partial(_workbook, 10)),
    ("Stack the cubes", "Adding in columns", partial(_workbook, 11)),
]

# The first nine picture drills also occupy lesson IDs 31–39.
# Dot cards and cube stacks are available as standalone practice.
MATH["bear"].extend(BEAR_DRILLS[:9])


def _picture_sums(page, history, count):
    """Introduce doubles, partners of ten and whole groups alongside fresh sums."""
    if page == 10:
        examples = [(3, 3), (6, 4), (0, 7), (4, 4), (2, 8), (0, 0)]
        numbers = range(10)
    else:
        examples = [(2, 2), (7, 3), (10, 6), (6, 6), (5, 5), (10, 10)]
        numbers = range(1, 11)
    fresh = [(a, b) for a in numbers for b in numbers if (a, b) not in examples]
    recent = []
    for event in history:
        v = event["question"].get("visual", {})
        if v.get("type") == "workbook" and v["page"] == page:
            recent.append((v["a"], v["b"]))
            if len(recent) == 15:
                break
    items = []
    while len(items) < count:
        # Start with three anchor sums at a time. Once all have appeared,
        # rotate the least recent one among four fresh sums.
        unseen = [pair for pair in examples if pair not in recent]
        pairs = unseen[:3] or [max(examples, key=recent.index)]
        pairs += random.sample([pair for pair in fresh if pair not in recent], 5 - len(pairs))
        random.shuffle(pairs)
        for pair in pairs[:count - len(items)]:
            q = _workbook(page, pair)
            items.append(dict(q, drill=page, kind="math", skill=BEAR_DRILLS[page - 1][1]))
        recent = (pairs + recent)[:15]
    if history:
        _include_retry("bear", "math", "drill", page, history, items)
    return items


def _trail(step, top, between=False):
    """Keep the spoken question and the picture on the same number path."""
    size = 3 if between else 5
    stride = abs(step)
    start = random.randint(0, top // stride - size + 1) * stride
    values = list(range(start, start + size * stride, stride))
    if step < 0:
        values.reverse()
    gap = 1 if between else random.randint(1, size - 1)
    answer, values[gap] = values[gap], None
    prompt = ", ".join("?" if n is None else str(n) for n in values)
    if between:
        prompt = f"What number is between {values[0]} and {values[2]}?"
        hint = "Go one up from the smaller number and one back from the bigger one."
    elif step == 1:
        hint = "Count up by one. Say a number for the empty spot too."
    elif step == -1:
        hint = "Count back one at a time. Keep going through the empty spot."
    else:
        hint = f"Start just before the gap. Hop ahead {step} more."
    return _question(prompt, answer, hint, visual=dict(type="trail", values=values))


def _two_hops(back=False):
    low = random.randint(1, 18)
    start = low + 2 if back else low
    q = _calc(start, 2, back, True)
    direction = "back" if back else "up"
    q["hint"] = f"Start at {start}. Count {direction} one, then one more."
    return q


def _teen_sum():
    ones = random.randint(1, 9)
    q = _calc(ones, 10, dots=True)
    q["hint"] = f"Start with the ten, even when it comes second. Count on {ones} more."
    return q


def _middle():
    numbers = random.sample(range(1, 21), 3)
    return _question("Which number is in the middle when you count up?", sorted(numbers)[1],
                     "Find the smallest and the biggest. Which number is left?",
                     choices=list(map(str, numbers)))


def _difference(fewer, top):
    big = random.randint(top - 5, top)
    small = random.randint(2 if top == 10 else 6, big - 1)
    more, less = random.choice((("ducks", "frogs"), ("cups", "plates"), ("cats", "dogs"),
                                ("apples", "pears"), ("hats", "coats")))
    ask = f"fewer {less} than {more}" if fewer else f"more {more} than {less}"
    prompt = f"You see {big} {more} and {small} {less}. How many {ask}?"
    return _question(prompt, big - small,
                     f"Pair up the {more} and {less}. How many {more} have no match?",
                     visual=dict(type="bar", whole=big, left=small, right=None))


def _split_stars():
    whole = random.randint(5, 10)
    hidden = random.randint(2, whole - 1)
    return _question(f"{whole} stars shine. Clouds hide {hidden}. How many can you see?",
                     whole - hidden, "Start with all the stars. Count back one for each hidden star.",
                     visual=dict(type="bond", whole=whole, left=hidden, right=None))


def _missing_part(whole, known, form):
    if form == "take":
        prompt = f"{whole} − ? = {known}"
        hint = f"Count back from {whole} to {known}. How many did you take away?"
    else:
        prompt = f"? + {known} = {whole}" if form == "first" else f"{known} + ? = {whole}"
        hint = f"Start at {known}. How many more do you need to reach {whole}?"
    left, right = (None, known) if form == "first" else (known, None)
    return _question(prompt, whole - known, hint,
                     visual=dict(type="bond", whole=whole, left=left, right=right))


def _little_family(form):
    whole = random.randint(5, 10)
    # Turning the sum around should visibly change the order.
    a = random.choice([n for n in range(1, whole) if form != "turn" or n * 2 != whole])
    b = whole - a
    if form == "join":
        return _question(f"{a} + {b}", whole, "The two small bars fit together to make the whole.",
                         visual=dict(type="bar", whole=None, left=a, right=b))
    if form == "turn":
        return _question(f"{a} + {b} = {b} + ?", a,
                         "The groups trade places. Which group do you still need?",
                         visual=dict(type="add", a=a, b=b))
    if form == "undo":
        return _question(f"{a} + {b} = {whole}. {whole} − {b} = ?", a,
                         "Put the groups together. Now take the second group away.",
                         visual=dict(type="subtract", a=whole, b=b))
    if form == "whole":
        return _question(f"? − {b} = {a}", whole,
                         f"Put the {b} you took away back with the {a} you kept.",
                         visual=dict(type="bar", whole=None, left=b, right=a))
    return _missing_part(whole, a, form)


def _twins(extra=False):
    n = random.randint(3, 9 if extra else 10)
    if extra:
        return _question(f"{n} + {n + 1}", 2 * n + 1, f"Double {n}, then count one more.",
                         visual=dict(type="add", a=n, b=n + 1))
    return _question(f"{n} + {n}", 2 * n, f"Count two equal rows of {n}.",
                     visual=_array(2, n))


def _fair_shares():
    n = random.randint(2, 10)
    return _question(f"Split {2 * n} dots into two equal rows. How many in each row?", n,
                     "Each row gets the same number of dots. Count just one row.",
                     visual=_array(2, n))


def _fill_ten():
    n = random.randint(2, 9)
    return _question(f"You have {n} stars. How many more make 10?", 10 - n,
                     f"Hold up {n} fingers. How many fingers are still down?",
                     visual=dict(type="count", n=n))


def _three_parts():
    a, extra = random.randint(1, 9), random.randint(1, 9)
    terms = [a, 10 - a, extra]
    random.shuffle(terms)
    return _question(" + ".join(map(str, terms)), 10 + extra,
                     f"Put {a} and {10 - a} together to make ten. Now add the number left over.")


def _cross_ten(start=None, back=False):
    a = start or random.randint(3, 7)
    b = random.randint(11 - a, 9)
    if back:
        q = _calc(a + b, b, True, True)
        q["hint"] = _subtraction_hint(a + b, b)
    else:
        q = _calc(a, b, dots=True)
        gap = 10 - a
        q["hint"] = f"Move {gap} from the second group to make ten in the first. Now add {b - gap} more."
    return q


def _change_ones(form, tens=1):
    base = 10 * tens
    low, high = sorted(random.sample(range(1, 10), 2))
    change = high - low
    if form == "gap":
        return _missing_part(base + high, base + low, "last")
    take = form == "take"
    ones = high if take else low
    q = _calc(base + ones, change, take, dots=tens == 1)
    sign = "−" if take else "+"
    q["hint"] = f"Keep the {base}. Work out {ones} {sign} {change} for the ones."
    return q


def _teen_family():
    whole = random.randint(11, 18)
    known = random.randint(whole - 9, 9)
    return _missing_part(whole, known, random.choice(("first", "take")))


def _count_pairs():
    n = random.randint(2, 10)
    return _question(f"How many dots in {n} pairs?", 2 * n,
                     "Each row is a pair. Count by twos, once for each row.",
                     visual=_array(n, 2))


def _bundles(part):
    n = random.randint(20, 50)
    tens, ones = divmod(n, 10)
    if part == "whole":
        prompt = f"{tens} tens and {ones} {'one' if ones == 1 else 'ones'} make ?"
        answer = n
        hint = "Count ten for each rod. Then count the loose cubes one by one."
    elif part == "tens":
        prompt, answer = f"How many tens are in {n}?", tens
        hint = "Count just the rods. Each one holds ten cubes."
    else:
        prompt, answer = f"How many loose ones are in {n}?", ones
        hint = "Count just the loose cubes. If all the cubes are in rods, pick zero."
    return _question(prompt, answer, hint, visual=dict(type="bundles", n=n))


def _ten_jump(back=False):
    n = random.randint(10, 40)
    q = _calc(n + 10 if back else n, 10, back)
    action = "Take away" if back else "Add"
    q["hint"] = f"{action} one whole ten. Keep the ones digit the same."
    return q


def _everyday_story(form):
    whole = random.randint(11, 20)
    a = random.randint(2, whole - 2)
    b = whole - a
    if form == "join":
        prompt = random.choice((
            f"{a} kids ride a bus. {b} more get on. How many ride now?",
            f"You pick {a} red apples and {b} green apples. How many apples in all?",
            f"{a} ducks swim. {b} more join them. How many ducks swim now?",
            f"Sam builds with {a} blocks. Jo adds {b} more. How many blocks in all?",
        ))
        return _question(prompt, whole, f"Start at {max(a, b)}. Count on {min(a, b)} more.",
                         visual=dict(type="bar", whole=None, left=a, right=b))
    if form == "take":
        prompt = random.choice((
            f"{whole} kids ride a bus. {a} get off. How many stay on?",
            f"A tree has {whole} apples. You pick {a}. How many are still on the tree?",
            f"There are {whole} ducks. Then {a} fly away. How many stay?",
            f"A tower has {whole} blocks. Sam takes off {a}. How many blocks are left?",
        ))
        hint = f"Start at {whole}. Count back {a}, one at a time."
    else:
        prompt = random.choice((
            f"A bus holds {whole} kids. There are {a} on it. How many more can ride?",
            f"You need {whole} apples. You have {a}. How many more do you need?",
            f"Of {whole} ducks, {a} are in the pond. How many are out of the pond?",
            f"Jo has {whole} blocks. There are {a} red ones. How many are other colors?",
        ))
        hint = f"Count up from {a} to {whole}. How many steps did it take?"
    return _question(prompt, b, hint, visual=dict(type="bar", whole=whole, left=a, right=None))


BEAR_STORIES = (partial(_everyday_story, "join"), partial(_everyday_story, "take"),
                 partial(_everyday_story, "gap"), partial(_difference, False, 20),
                 partial(_difference, True, 20))


def _story_slot(slot=None):
    # A level-90 miss from mixed practice must also fit a later story round.
    if slot is None:
        slot = random.randrange(len(BEAR_STORIES))
    return dict(BEAR_STORIES[slot](), slot=slot)


def _story_round(level, history, count):
    """Keep one of each story in a set, even when repeating a missed one."""
    retry = next((q for q in recurring(history) if q.get("level") == level), None)
    skill = MATH["bear"][level - 1][1]
    items, slots = [], range(len(BEAR_STORIES))
    while len(items) < count:
        batch = random.sample(slots, min(len(slots), count - len(items)))
        if retry and retry["slot"] not in batch:
            batch[random.randrange(len(batch))] = retry["slot"]
        for slot in batch:
            if retry and retry["slot"] == slot:
                q = deepcopy(retry)
                random.shuffle(q["choices"])
            else:
                q = _story_slot(slot)
                q["choices"] = _choices(int(q["answer"]), level)
            items.append(dict(q, skill=skill, level=level, kind="math"))
        retry = None
    return items


# Append after all nine workbook pages. These IDs also identify saved lessons
# in review, while the topic links each lesson to its own guided example.
BEAR_MATH = [
    # 40–50. Follow a number path, take apart teens and compare quantities.
    ("Trail of lights", "Counting up to 20", "kStepsUp", partial(_trail, 1, 20)),
    ("Countdown", "Counting down from 20", "kStepsDown", partial(_trail, -1, 20)),
    ("Two hops up", "Two more to 20", "kStepsMore", _two_hops),
    ("Two hops back", "Two fewer to 20", "kStepsLess", partial(_two_hops, True)),
    ("A ten and ones", "Building teens with 10", "kTeensBuild", _teen_sum),
    ("Count the extras", "Finding the ones in a teen", "kTeensExtra",
     lambda: _missing_part(random.randint(11, 19), 10, "last")),
    ("Back to ten", "Taking ones from a teen", "kTeensBack",
     lambda: _missing_part(random.randint(11, 19), 10, "take")),
    ("In between", "Between two neighbors", "kCompareBetween", partial(_trail, 1, 20, True)),
    ("Middle of three", "Ordering three numbers to 20", "kCompareMiddle", _middle),
    ("How many more?", "Comparison story to 10 (more)", "kCompareMore", partial(_difference, False, 10)),
    ("How many fewer?", "Comparison story to 10 (fewer)", "kCompareFewer", partial(_difference, True, 10)),
    # 51–58. Change which part of an addition or subtraction fact is missing.
    ("Join the groups", "Combining two parts to 10", "kPartsJoin", partial(_little_family, "join")),
    ("Split the stars", "Two-part story problems to 10", "kPartsSplit", _split_stars),
    ("Finish the sum", "Missing second part to 10", "kPartsEnd", partial(_little_family, "last")),
    ("Find the first part", "Missing first part to 10", "kPartsStart", partial(_little_family, "first")),
    ("Turn it around", "Switching addends", "kFamilyTurn", partial(_little_family, "turn")),
    ("Undo the sum", "Related subtraction facts", "kFamilyUndo", partial(_little_family, "undo")),
    ("What went away?", "Missing amount taken away", "kFamilyGone", partial(_little_family, "take")),
    ("What was there?", "Missing starting amount", "kFamilyWhole", partial(_little_family, "whole")),
    # 59–69. Find equal groups and use a ten to simplify trickier facts.
    ("Twin groups", "Doubling groups to 20", "kTwinsDouble", _twins),
    ("One extra", "Doubles plus one", "kTwinsPlus", partial(_twins, True)),
    ("Two fair shares", "Splitting into two equal groups", "kTwinsHalf", _fair_shares),
    ("Fill the ten", "Complements to 10", "kMakeTenFill", _fill_ten),
    ("Fill twenty", "Complements to 20", "kMakeTenTwenty",
     lambda: _missing_part(20, random.randint(11, 19), "last")),
    ("Three friends", "Adding three by making 10", "kMakeTenThree", _three_parts),
    ("From twenty", "Subtracting from 20", "kMakeTenBack",
     lambda: _calc(20, random.randint(1, 10), True, True)),
    ("Start at nine", "Making 10 from 9", "kBridgeNine", partial(_cross_ten, 9)),
    ("Start at eight", "Making 10 from 8", "kBridgeEight", partial(_cross_ten, 8)),
    ("Cross ten", "Making 10 to add", "kBridgeOver", _cross_ten),
    ("Cross back", "Subtracting through 10", "kBridgeBack", partial(_cross_ten, back=True)),
    # 70–77. Change a teen number, then count in equal steps.
    ("Keep the ten", "Adding ones to a teen", "kTeenFactsAdd", partial(_change_ones, "add")),
    ("Take from the ones", "Subtracting ones from a teen", "kTeenFactsTake", partial(_change_ones, "take")),
    ("Between two teens", "Missing addends between teens", "kTeenFactsGap", partial(_change_ones, "gap")),
    ("Teen families", "Related facts across 10", "kTeenFactsFamily", _teen_family),
    ("Count the pairs", "Counting pairs to 20", "kHopsPairs", _count_pairs),
    ("By twos to 30", "Counting by twos", "kHopsTwo", partial(_trail, 2, 30)),
    ("High fives", "Counting by fives to 50", "kHopsFive", partial(_trail, 5, 50)),
    ("Big jumps", "Counting by tens to 100", "kHopsTen", partial(_trail, 10, 100)),
    # 78–85. Read two-digit numbers, then change one place at a time.
    ("Bundle up", "Building numbers to 50", "kBundlesBuild", partial(_bundles, "whole")),
    ("Count the tens", "Tens digit to 50", "kBundlesTens", partial(_bundles, "tens")),
    ("Loose ones", "Ones digit to 50", "kBundlesOnes", partial(_bundles, "ones")),
    ("Pick a number", "Comparing numbers to 50", "kBundlesCompare",
     lambda: _compare(10, 50, random.choice((True, False)))),
    ("New neighbors", "Before and after to 50", "kBiggerSteps",
     lambda: _neighbor(50, random.choice((-1, 1)))),
    ("Ten more", "Adding one ten to 50", "kBiggerMore", _ten_jump),
    ("Ten less", "Removing one ten to 50", "kBiggerLess", partial(_ten_jump, True)),
    ("Little steps", "Changing just the ones to 50", "kBiggerOnes",
     lambda: _change_ones(random.choice(("add", "take")), random.randint(2, 4))),
    # 86–90. Decide how the quantities in an everyday story fit together.
    ("Gather together", "Addition story problems to 20", "kStoriesJoin", BEAR_STORIES[0]),
    ("Heading home", "Subtraction story problems to 20", "kStoriesTake", BEAR_STORIES[1]),
    ("Find the rest", "Missing parts in a story to 20", "kStoriesGap", BEAR_STORIES[2]),
    ("Match them up", "Comparison story problems to 20", "kStoriesCompare", _mix(*BEAR_STORIES[3:])),
    ("Story explorer", "Mixed story problems to 20", "kStoriesMix", _story_slot),
]
MATH["bear"].extend((title, skill, factory) for title, skill, _, factory in BEAR_MATH)


PUNCTUATION = "Use Shift with 1 for !, slash for ? and semicolon for :."
HUNTS = [
    ("Alphabet hunt", "All 26 letters", HOME, string.ascii_lowercase),
    ("Number hunt", "Digits 0 to 9", "Reach above the top row for numbers.", string.digits),
    ("Punctuation", "Punctuation marks", PUNCTUATION, ",.;/'-?!:"),
    ("Capital hunt", "Shift and letters", SHIFT, string.ascii_uppercase),
]


def _typing_drills(kid):
    hunts = [_keys(title, skill, hint, " ".join(pool)) for title, skill, hint, pool in HUNTS]
    if kid == "bear":
        reading = [
            _keys("Game words", "Short game words", WORDS,
                  "run hop win key gem map get go box fun red hat ice jump star coin play"),
            _keys("Two words", "Short phrases", SPACE,
                  "go up|a gem|red box|run fast|get it|my map|big win|blue key|we win|a star"),
            _keys("Little lines", "Simple sentences", SHIFT,
                  "I can hop.|We win!|I see it.|Is it red?|It is fun.|Run fast!|Go up.|I can play."),
            _keys("Tiny tales", "Two short lines", SPACE,
                  "I run. I win!|I see it. A gem!|We hop. We go up.|I see a cat. It naps."
                  "|A bell rings. We go.|I get a key. It fits!|We play. We laugh."),
        ]
    else:
        reading = [
            _keys("Game words", "Game vocabulary", WORDS,
                  "quest puzzle jump coin portal treasure level castle magic climb unlock explore "
                  "finish shortcut lantern rocket bridge compass village bonus sparkle dragon"),
            _keys("Adventure pairs", "Game phrases", SPACE,
                  "collect a coin|light the lantern|find a shortcut|jump the gap|open the gate"
                  "|climb a tower|cross the bridge|follow the star|solve the puzzle|level up"),
            _keys("Quest lines", "Longer sentences", SHIFT,
                  "Which path leads to the castle?|I found 8 coins and a silver key."
                  "|Quick, jump over the icy river!|Let's explore the old forest."
                  "|The little fox ran up the hill.|My last clue was a golden star."
                  "|Pack 2 warm hats and a scarf.|Can you unlock the secret door?"),
            _keys("Tiny tales", "Short paragraphs", WORDS,
                  "A fox slips into the cave. A tiny lantern lights its path."
                  "|The bridge is gone! We build a raft and float across the river."
                  "|I find a map under the snow. A red X marks the old tower."
                  "|Can we reach the top? We count 30 steps and ring the bell."
                  "|The gate has 3 locks. A little bird drops the final key."
                  "|A comet streaks across the sky. Did you see its long tail?"
                  "|The puzzle box clicks open. Inside is a note from Bear!"),
        ]
    return hunts + reading + [_keys("Tricky keys", "Personal key practice", HOME,
                                    "fj jf df kj ff jj as kl dk sl")]


DRILLS = {
    ("fox", "math"): MATH_DRILLS,
    ("bear", "math"): BEAR_DRILLS,
    ("fox", "typing"): _typing_drills("fox"),
    ("bear", "typing"): _typing_drills("bear"),
}


# Extra levels append to the original tracks. Their positions are permanent
# because progress and spaced review refer to the one-based lesson numbers.
def _array(rows, cols):
    return dict(type="array", rows=rows, cols=cols)


def _times(a, b, hint, picture=False):
    q = _question(f"{a} × {b}", a * b, hint)
    if picture and a > 0 and b > 0:
        q["visual"] = _array(a, b)
    return q


def _groups(repeated=False):
    n, size = random.randint(2, 5), random.randint(2, 5)
    hint = f"Count {n} rows. Add {size} once for each row."
    if repeated:
        return _question(" + ".join([str(size)] * n), n * size, hint,
                         visual=_array(n, size))
    return _times(n, size, hint, picture=True)


def _rotate():
    a, b = random.sample(range(2, 7), 2)
    return _question(f"{a} × {b} = {b} × ?", a,
                     "Turn the picture sideways. The rows become columns.",
                     visual=_array(a, b))


TABLE_HINT = {
    0: "Each group is empty. Count what you have in all.",
    1: "Each group has one. Count the groups.",
    2: "Double the number of pairs.",
    3: "Double the number of rows, then add that number once more.",
    4: "Double the number of rows. Then double that answer.",
    5: "Count by fives. Your answer ends in 5 or 0.",
    6: "Use five dots in each row, then add one more per row.",
    7: "Work out five in each row and two in each row. Add them.",
    8: "Double the number of rows three times.",
    9: "Start with ten in each row. Take away one per row.",
    10: "Each row is one ten. How many tens do you have?",
    11: "Think of ten in each row and one more in each row.",
    12: "Add ten per row and two more per row.",
}


def _table_fact(n, picture=True):
    a = random.randint(1, 12)
    return _times(a, n, TABLE_HINT[n], picture)


def _skip():
    step = random.choice((2, 5, 10))
    start = random.randint(1, 9) * step
    return _question(f"{start}, {start + step}, {start + 2*step}, ?", start + 3*step,
                     "How far did you jump between numbers? Jump that far once more.")


def _group_story(big=False):
    count = random.randint(12, 99) if big else random.randint(2, 10)
    size = random.randint(2, 9) if big else random.choice((2, 5, 10))
    groups, things = random.choice((("trays", "rolls"), ("bags", "shells"),
                                    ("boxes", "pencils"), ("vases", "roses")))
    return _question(f"{count} {groups} hold {size} {things} each. How many {things} in all?",
                     count * size, "Multiply the number of groups by the amount in each.",
                     factors=[count, size])


def _quotient(total, divisor, prompt=None, hint=None):
    return _question(prompt or f"{total} ÷ {divisor}", total // divisor,
                     hint or f"What number times {divisor} makes {total}?",
                     visual=dict(type="division", a=total, b=divisor))


def _sharing(per_group):
    size, n = random.randint(2, 8), random.randint(2, 6)
    total = size * n
    items = random.choice(("beads", "shells", "buttons", "tiles"))
    if per_group:
        return _quotient(total, n, f"Share {total} {items} equally in {n} bags. How many per bag?",
                         "Give each bag one at a time. Count how many are in one bag.")
    return _quotient(total, size, f"Pack {total} {items} in groups of {size}. How many groups?",
                     f"Count up by {size}. Count your jumps to find how many groups.")


def _divide_by(n):
    return _quotient(n * random.randint(1, 12), n)


def _family(tables, missing=None):
    a, b = random.randint(2, 12), random.choice(tables)
    total = a * b
    if missing == "factor":
        return _question(f"? × {b} = {total}", a,
                         f"Use division. Split {total} into groups of {b}.")
    if missing == "whole":
        return _question(f"? ÷ {b} = {a}", total,
                         f"Multiply {b} groups of {a} to rebuild the whole.")
    if missing == "divisor":
        return _question(f"{total} ÷ ? = {a}", b,
                         f"How many groups of {a} fit into {total}?")
    if random.choice((True, False)):
        return _quotient(total, b)
    return _times(a, b, f"Think about {a} equal groups of {b}. Check with division.")


def _split_rows():
    extra, n = random.randint(1, 5), random.randint(3, 9)
    return _question(f"5 rows of {n} dots and {extra} more " +
                     ("row" if extra == 1 else "rows") + f" of {n}. How many dots?",
                     (5 + extra) * n,
                     f"Find 5 × {n} and {extra} × {n}. Add the two parts.",
                     visual=_array(5 + extra, n))


def _square():
    n = random.randint(2, 12)
    return _times(n, n, "A square has as many rows as columns.", picture=True)


def _spending(change=False):
    n, cost = random.randint(2, 8), random.randint(2, 12)
    price = n * cost
    items = random.choice(("stickers", "stamps", "beads", "cards"))
    if change:
        return _question(f"I have 100 cents. I buy {n} {items} at {cost} cents each. How many cents are left?",
                         100 - price, "Find the total cost, then take it away from 100 cents.")
    return _question(f"How many cents for {n} {items} at {cost} cents each?", price,
                     "Find the cost of all the items by multiplying.", factors=[n, cost])


def _four_signs():
    return random.choice((_facts(18), partial(_family, range(2, 13))))()


def _big_product(kind):
    n = random.randint(2, 9)
    if kind == "tens":
        return _times(10 * random.randint(2, 9), n,
                      "Multiply the tens digit first. Your answer is that many tens.")
    if kind == "plain":
        n = random.randint(2, 4)
        a = 10 * random.randint(1, 9 // n) + random.randint(1, 9 // n)
        return _times(a, n, "Multiply the ones, then multiply the tens.")
    if kind == "carry":
        a = random.randint(1, 9) * 10 + random.randint(1 + 9 // n, 9)
        return _times(a, n, "Multiply the ones. Trade every ten ones for a ten and carry it.")
    a = random.randint(100, 999 // n)
    return _times(a, n, "Start with ones. Add each carry to the next product.")


def _long_exact(kind):
    if kind == "short":
        divisor = random.randint(2, 8)
        quotient = random.randint(11, 99 // divisor)
    elif kind == "long":
        divisor = random.randint(3, 9)
        quotient = random.randint(34, 99)
    else:
        divisor = random.randint(2, 9)
        quotient = random.choice((random.randint(101, 109), 10 * random.randint(2, 9)))
    return _quotient(quotient * divisor, divisor,
                     hint="Divide from the left. Bring down each digit. Write a zero if needed.")


def _packing(left_over):
    per_box = random.randint(3, 9)
    full = random.randint(2, 12)
    extra = random.randint(1, per_box - 1)
    total = per_box * full + extra
    if left_over:
        return _question(f"Pack {total} eggs in boxes of {per_box}. How many eggs are left over?",
                         extra, "Find the largest whole number of boxes. Subtract those eggs.")
    return _question(f"Pack {total} eggs in boxes of {per_box}. How many boxes can you fill?",
                     full, "Count full boxes only. You will have some extra eggs.")


def _garden(perimeter):
    a, b = random.randint(2, 12), random.randint(2, 12)
    if perimeter:
        return _question(f"A garden is {a} m long and {b} m wide. How many meters around it?",
                         2 * (a + b), "Add one long side and one short side. Double that length.")
    return _question(f"A floor has {a} rows of {b} square tiles. How many tiles cover the floor?",
                     a * b, "Count how many tiles in one row. Multiply by the number of rows.",
                     visual=_array(a, b))


def _minutes():
    a, b = random.randint(2, 9), random.choice((5, 10, 12, 15, 20, 30))
    unit = random.choice(("songs", "games", "lessons"))
    return _question(f"{a} {unit} take {b} minutes each. How many minutes altogether?",
                     a * b, "Each group lasts the same time. Multiply to find the total.",
                     factors=[a, b])


def _centimeters():
    a, b = random.randint(1, 9), random.randint(2, 99)
    return _question(f"How many centimeters are in {a} m and {b} cm?", a * 100 + b,
                     "One meter is 100 centimeters. Count the hundreds, then add the rest.")


def _compare_groups():
    a, multiple = random.randint(2, 12), random.randint(2, 9)
    return _question(f"Leo has {a} shells. Lily has {multiple} times as many. How many does Lily have?",
                     a * multiple, f"Picture {multiple} equal bars, each with {a} shells.",
                     factors=[a, multiple])


def _two_steps(kind):
    a, b = random.randint(2, 9), random.randint(2, 12)
    extra = random.randint(2, 15)
    if kind == "plus":
        return _question(f"{a} bags hold {b} marbles each. I add {extra} loose ones. How many marbles?",
                         a * b + extra, "Multiply to count the bagged marbles. Add the loose ones.")
    if kind == "minus":
        return _question(f"Set aside {extra} of {a*b + extra} rolls. Share the rest among {a} kids. How many each?",
                         b, "Subtract the rolls set aside, then divide the rest equally.")
    left = random.randint(2, a*b - 2)
    return _question(f"Share {left} red and {a*b-left} blue beads equally among {a} kids. How many each?",
                     b, "Add both colors. Divide the total by the number of kids.")


def _capstone():
    return random.choice((_garden, _spending, _packing, _sharing))(random.choice((True, False)))


ALL_TABLES = range(2, 13)

# (title, skill, teaching topic, generator). Keep the topic beside its generator
# so the Learn first screen never has to guess from a level number or title.
EXTENDED_MATH = [
    # 31–40. See equal groups before recalling the first facts.
    ("Equal groups", "Reading multiplication arrays", "groups", _groups),
    ("Add it again", "Repeated addition", "repeat", partial(_groups, True)),
    ("Turn the array", "Switching factors", "rotate", _rotate),
    ("Empty baskets", "Multiply by zero", "times0", partial(_table_fact, 0)),
    ("One by one", "Multiply by one", "times1", partial(_table_fact, 1)),
    ("Pairs parade", "Multiply by two", "times2", partial(_table_fact, 2)),
    ("High fives", "Multiply by five", "times5", partial(_table_fact, 5)),
    ("Bunches of ten", "Multiply by ten", "times10", partial(_table_fact, 10)),
    ("Number hops", "Count by 2, 5 and 10", "skip", _skip),
    ("Market day", "Equal group stories", "groupsStory", _group_story),
    # 41–50. Two meanings of division, then fact families.
    ("Share fairly", "Find the size of each share", "share", partial(_sharing, True)),
    ("Bag it up", "Find the number of groups", "pack", partial(_sharing, False)),
    ("Halves", "Divide by two", "divide2", partial(_divide_by, 2)),
    ("Sets of five", "Divide by five", "divide5", partial(_divide_by, 5)),
    ("Bundle the tens", "Divide by ten", "divide10", partial(_divide_by, 10)),
    ("Tricycle race", "Multiply by three", "times3", partial(_table_fact, 3)),
    ("Thirds", "Divide by three", "divide3", partial(_divide_by, 3)),
    ("Double twice", "Multiply by four", "times4", partial(_table_fact, 4)),
    ("Four equal parts", "Divide by four", "divide4", partial(_divide_by, 4)),
    ("Friendly families", "Related facts with 2–5 and 10", "family", partial(_family, (2, 3, 4, 5, 10))),
    # 51–60. Build less familiar facts from known parts.
    ("Six by six", "Multiply by six", "times6", partial(_table_fact, 6)),
    ("Days in a week", "Multiply by seven", "times7", partial(_table_fact, 7)),
    ("Double three times", "Multiply by eight", "times8", partial(_table_fact, 8)),
    ("One less than ten", "Multiply by nine", "times9", partial(_table_fact, 9)),
    ("Split the rows", "Partial products with arrays", "split", _split_rows),
    ("Tens plus ones", "Multiply by eleven", "times11", partial(_table_fact, 11)),
    ("By the dozen", "Multiply by twelve", "times12", partial(_table_fact, 12)),
    ("Square tiles", "Square numbers to 144", "square", _square),
    ("Table challenge", "Mixed multiplication to 12", "recall",
     lambda: _table_fact(random.randint(0, 12), False)),
    ("Sticker shop", "Find the total cost", "price", _spending),
    # 61–70. Fact recall and reasoning with unknowns.
    ("Sort by six", "Divide by six", "divide6", partial(_divide_by, 6)),
    ("Count the weeks", "Divide by seven", "divide7", partial(_divide_by, 7)),
    ("Groups of eight", "Divide by eight", "divide8", partial(_divide_by, 8)),
    ("Nine at a time", "Divide by nine", "divide9", partial(_divide_by, 9)),
    ("Larger groups", "Divide by eleven or twelve", "divide12", lambda: _divide_by(random.choice((11,12)))),
    ("Missing factor", "Find a factor", "factor", partial(_family, ALL_TABLES, "factor")),
    ("Find the total", "Missing dividend", "dividend", partial(_family, ALL_TABLES, "whole")),
    ("How many groups?", "Missing divisor", "divisor", partial(_family, ALL_TABLES, "divisor")),
    ("Family reunion", "Related facts to 12", "bigFamily", partial(_family, ALL_TABLES)),
    ("Four signs", "Four operations with small facts", "four", _four_signs),
    # 71–80. Place value, carrying, long division and leftovers.
    ("Whole tens", "Multiply tens by one digit", "tens", partial(_big_product, "tens")),
    ("Multiply in parts", "Two digits without carrying", "plain", partial(_big_product, "plain")),
    ("Carry the tens", "Two digits with carrying", "carryProduct", partial(_big_product, "carry")),
    ("Hundreds of dots", "Three digits times one digit", "large", partial(_big_product, "large")),
    ("At the bakery", "Large multiplication stories", "product", partial(_group_story, True)),
    ("Divide two digits", "Two-digit dividends", "shortDivision", partial(_long_exact, "short")),
    ("Divide hundreds", "Three-digit dividends", "longDivision", partial(_long_exact, "long")),
    ("Hold that place", "Zeros in quotients", "long", partial(_long_exact, "zero")),
    ("Leftover eggs", "Find only the remainder", "leftover", partial(_packing, True)),
    ("Fill the boxes", "Full groups with leftovers", "full", partial(_packing, False)),
    # 81–90. Apply operations to measurements, money and multistep stories.
    ("Tile a floor", "Area using square tiles", "area", partial(_garden, False)),
    ("Garden fence", "Perimeter of rectangles", "perimeter", partial(_garden, True)),
    ("Music practice", "Equal intervals of time", "minutes", _minutes),
    ("Ribbon lengths", "Meters and centimeters", "metric", _centimeters),
    ("Shell collectors", "Multiplicative comparison", "multiple", _compare_groups),
    ("Count my change", "Two-step money stories", "change", partial(_spending, True)),
    ("Loose marbles", "Multiply and add", "productPlus", partial(_two_steps, "plus")),
    ("Save some first", "Subtract and divide", "differenceShare", partial(_two_steps, "minus")),
    ("Bead bracelets", "Add and divide", "sumShare", partial(_two_steps, "share")),
    ("Math explorer", "Choose operations in stories", "capstone", _capstone),
]
MATH["fox"].extend((title, skill, factory) for title, skill, _, factory in EXTENDED_MATH)


# Each lesson practices real words in context. Its first and last examples
# also supply short guided keyboard demonstrations before a scored round.
EXTENDED_TYPING = [
    # 31–40. Build a rhythm for common letter combinations and endings.
    ("The th team", "Words with th", "Reach for T with your left pointer and H with your right.",
     "the third path|through the gate|think of three|thick thread|thank them|that thin branch|under the bath mat|the other side"),
    ("Shells and ships", "Sh and ch sounds", "Keep your right pointer ready for the H in each pair.",
     "ship to shore|shiny shells|choose a chair|a cheerful child|fresh cheese|a short chat|catch a fish|a ship at the dock"),
    ("Blending sounds", "Consonant blends", "Read the first two letters together before you type.",
     "green grapes|bright brass|a slow sled|fresh frost|small steps|a brave frog|the glass bowl|climb the cliff"),
    ("Two quick taps", "Doubled letters", "Lift your finger just a little between two taps on one key.",
     "little kittens|a yellow bell|the happy puppy|a fluffy rabbit|a sunny hill|a glass of milk|a muddy puddle|green grass"),
    ("Side by side", "Vowel pairs", "Look for two vowels together. Give each one a clear tap.",
     "rain on the roof|a blue boat|read a book|a bright moon|the queen bee|seeds in soil|a train ride|peach pie"),
    ("Word builders", "Compound words", "See two words inside one. Leave out the space between them.",
     "snowflake|lighthouse|starfish|rainbow|footprint|sunflower|firefly|toothbrush|playground|bookcase|mailbox|pancakes"),
    ("In motion", "The ing ending", "Find I with your right middle finger, N with your right pointer, then G with your left.",
     "skating on ice|running home|making a kite|flying high|baking bread|singing softly|ringing bells|walking the dog"),
    ("Yesterday", "The ed ending", "Use your left middle finger for both E and D. Reach up and back.",
     "played a game|jumped for joy|opened the box|planted seeds|helped a friend|picked berries|rolled downhill|painted a ship"),
    ("A pair of tails", "The ly and ful endings", "Finish each word before your thumb taps the space bar.",
     "slowly and softly|a cheerful song|quietly at night|a helpful sign|safely home|a careful step|neatly folded|a joyful sound"),
    ("Little links", "Common word groups", "Read a few short words at a time. Keep the spaces light.",
     "in the middle of|at the end of|as soon as we can|on the way home|one of the best|here and there|all around us|if you can see it"),
    # 41–50. Use punctuation and capitals with confidence.
    ("Join the words", "Contractions", "Use your right pinky for the apostrophe. Leave no space inside the word.",
     "I'm ready.|It's snowing.|We can't wait.|Don't forget me.|We'll be there.|You're kind.|Let's go out.|She's my friend."),
    ("Whose is it?", "Possessive nouns", "Tap the apostrophe just before the s in the owner's name.",
     "Fox's book|Bear's hat|the dog's dish|Mom's garden|the fox's den|the baker's shop|the bird's nest|the king's horse"),
    ("Rare letters", "Q, X and Z in context", "Let your left pinky reach up for Q and down for Z. Use your ring finger for X.",
     "a quick fox|six quiet zebras|a quilt in a box|a zigzag path|an extra puzzle|the queen's quiz|a frozen pond|exactly six"),
    ("Postcards", "Capitalized place names", "Use Shift for the first letter of every name. Let go for the next letter.",
     "From New York|A trip to Boston|Across Lake Erie|A train to Denver|In North Dakota|The Red Sea|Near Mount Fuji|Along the Nile"),
    ("A short dash", "Hyphenated numbers", "Reach to the right of zero for the hyphen. Keep both sides close.",
     "twenty-one days|thirty-two steps|forty-five stars|fifty-six beads|sixty-three books|seventy-four birds|eighty-nine miles|ninety-nine dots"),
    ("Three favorites", "Commas in lists", "Tap comma with your right middle finger, then one space.",
     "red, blue, and gold|cats, dogs, and fish|bread, jam, and tea|bells, stars, and bows|apples, pears, and plums|sun, wind, and rain|pens, books, and bags"),
    ("Calling friends", "Commas around names", "Watch where the name goes. Put the comma right next to the word before it.",
     "Fox, look up!|Thank you, Mom.|Bear, come see this.|Can you help, Dad?|Welcome, Sam!|Ben, take a turn.|Good night, Lily."),
    ("Ask away", "Capitalized questions", "Use the pinky on the other hand for Shift. End with Shift and slash.",
     "Who left a note?|Is the door open?|What did you find?|Where is the key?|How far can we go?|When will it snow?|Can I have a turn?"),
    ("What a surprise!", "Exclamation marks", "Hold right Shift and tap 1 for the exclamation mark.",
     "What a big kite!|We did it!|Look at that cloud!|The boat floats!|What a clever idea!|I found the path!|Here comes the train!"),
    ("Speaking aloud", "Quotation marks", "Hold left Shift and tap the apostrophe key for each double quote.",
     '"Hi," said Jo.|Ben said, "Run!"|"Is it time?" I asked.|Mia said, "Yes!"|"Look up!" said Finn.|I said, "Your turn."|"Come in," said May.'),
    # 51–60. Copy useful numbers, labels and short instructions.
    ("Number pairs", "Two-digit numbers", "Check both digits before returning to the letters.",
     "Room 24 is open.|Turn to page 81.|We found 56 beads.|It took 37 steps.|Read chapter 12.|Count 90 stars.|Find 43 on the map."),
    ("Price tags", "Dollars and cents", "Hold right Shift and tap 4 for the dollar sign. Type both cents digits.",
     "A pen is $1.25.|A book is $4.50.|The fare is $2.00.|I saved $3.75.|A kite costs $6.95.|My change is $0.80.|The total is $9.10."),
    ("On the clock", "Clock times", "Hold left Shift and tap semicolon for the colon between hours and minutes.",
     "At 9:15 we read.|Lunch is at 12:30.|We sing at 2:05.|The bus left at 8:40.|Meet me at 3:10.|We start at 7:00.|The bell rings at 4:25."),
    ("Calendar squares", "Dates with slashes", "Use the slash beside the period. Leave no spaces inside the date.",
     "Meet on 3/12.|Trip on 6/15.|Due on 4/21.|Party on 8/30.|The show is on 7/14.|My note says 2/10.|Save the date 5/20."),
    ("Special dates", "Months, days and years", "Type a capital for the month and a comma after the day.",
     "December 8, 2030|January 1, 2050|April 1, 2040|June 21, 2020|February 29, 2032|March 14, 2000|August 10, 2035"),
    ("Number sentences", "Plus, minus and equals", "Copy the whole fact. Hold Shift on the equals key to make a plus sign.",
     "12 + 8 = 20|15 - 6 = 9|25 + 17 = 42|40 - 23 = 17|19 + 4 = 23|76 - 18 = 58|32 + 9 = 41|90 - 44 = 46"),
    ("A little extra", "Parentheses", "Hold left Shift. Tap 9 to open a pair and 0 to close it.",
     "A pet (a cat) ran in.|Jo (my cousin) came too.|Max (our dog) can sit.|Take a hat (any color).|The box (a big one) fell.|A gift (for you) came."),
    ("Map labels", "Labels and codes", "Notice the capitals, hyphens and numbers. Check them in order.",
     "Gate B-12 is open.|Find shelf A-7.|Take path C-3.|Our seats are D-14 and D-15.|We are on bus R-5.|My book is on rack F-9."),
    ("Two short steps", "Sequential directions", "Pause at the period and plan the next capital.",
     "Fold the paper. Open it up.|Pick a color. Draw a star.|Roll the dice. Move ahead.|Ring the bell. Wait here.|Add the milk. Stir it in.|Turn left. Cross the path."),
    ("Clue cards", "Questions and answers", "Check the punctuation at the end of each little sentence.",
     "Is it cold? Yes, it is.|Who can help? I can!|Where is it? Look down.|Can it fly? It has wings!|Who rang? It was Ben.|What is next? A surprise!"),
    # 61–70. Build endurance by typing phrases as units.
    ("Tongue twisters", "Repeated starting sounds", "Read the line aloud once. Look for repeated first letters.",
     "Five fluffy foxes found fresh figs.|Sam sees seven silver stars.|Tiny turtles tiptoe toward town.|Big blue birds balance on branches.|Little lambs leap over logs.|Misty mornings make me merry."),
    ("Rhyming lines", "Matching word endings", "Notice the spellings of the words that sound alike.",
     "A small red boat will float.|I see a bee beside a tree.|The bright moon will rise soon.|A tiny mouse ran past the house.|A little bear sat on a chair.|The white kite flew out of sight."),
    ("Animal actions", "Strong action words", "Read the action word before your fingers reach it.",
     "The rabbit wriggles under the gate.|A red squirrel scampers up the oak.|The little turtle paddles to a log.|The barn owl glides across the field.|A tiny chipmunk peeks out of a hole.|The duck splashes in the pond."),
    ("Follow the recipe", "Ingredients and amounts", "Move from the number row to the letters without looking down.",
     "Mix 2 cups of flour in a bowl.|Add 1 spoonful of honey.|Pour in 3 cups of cold milk.|Wash 4 apples and 2 pears.|Count out 12 little paper cups.|Set a timer for 10 minutes."),
    ("Two ideas", "Joining clauses", "Pause after the comma and look for the joining word.",
     "The wind rose, and my kite flew high.|I ran fast, but the bus was gone.|It was dark, so we lit a lamp.|We can walk, or we can ride bikes.|I was tired, but I finished my book.|I opened the door, and a cat came in."),
    ("Find the path", "Directions and distances", "Read each direction as one little group of words.",
     "Turn right and walk 8 steps north.|Cross the bridge and follow the river.|At the fork, take the path to the left.|Walk west until you see a red barn.|Go 14 steps past the tall oak tree.|Follow the fence to the garden gate."),
    ("Game night", "Scores and comparisons", "Watch the numbers carefully when you switch between teams.",
     "The blue team won by 3 points!|I have 15 stars and Bear has 12.|Can we score 20 points together?|We rolled two 6s in the final round.|The score is tied at 8 points each.|Our team needs 4 more coins to win."),
    ("Thank-you notes", "Writing with gratitude", "Use a comma after the name of the person you thank.",
     "Fox, thanks for pulling my sled.|Bear, thanks for the warm scarf.|Mia, thanks for teaching me to skate.|Max, thank you for the tasty soup.|Jay, thanks for the lift up the hill.|Jo, thank you for sharing your skates."),
    ("A kind reply", "Conversation turns", "Give each speaker a capital and put the ending inside the quotes.",
     'I said, "You can have the first turn."|"Thank you," she said with a smile.|He asked, "Would you like some help?"|"Yes, please!" I said to my friend.|My brother said, "I saved you a seat."|"I can share," said the little girl.'),
    ("Around the house", "Family messages", "Keep your eyes on the next word and your hands near the home row.",
     "Bear, I put your boots by the door.|Mom, I filled the bird feeder today.|Dad, can we read another chapter?|I saved two cookies for you, Fox.|The blue blanket is on the chair.|I put your clean socks in the basket."),
    # 71–90. Everyday writing, observations, and short narratives.
    ("Notes on the fridge", "Practical reminders", "Read a few words ahead and let your thumbs handle the spaces.", "Your library book is in the front pocket of your bag.|I fed the fish. Please leave the lid on the tank.|Bear, I saved the last blue sticker for you.|The red mittens are drying by the kitchen door.|Please bring the basket back when you finish the picnic.|Dad, your keys are beside the bowl of green apples."),
    ("Paper fans", "Step by step directions", "Pause at each period. Start the next step with a capital.", "Pick a sheet of paper and draw bright stripes on one side.|Fold a thin strip along the short edge of the paper.|Turn the sheet over and fold another strip the same width.|Keep flipping and folding until you reach the far edge.|Pinch one end of the folded paper and wrap it with tape.|Spread out the other end. Give your new fan a wave!"),
    ("A busy Saturday", "Times and plans", "Reach up to the number row and return to the home keys.", "We meet at the park at 9 for a walk with the dogs.|At 10 we pick up the picnic basket from Grandma.|Leave time for a game of catch before lunch at noon.|The puppet show starts at 2. We can sit in the front row.|Can you meet us at the old clock tower at 3?|By 5 we need to be home to set the table for supper."),
    ("Weather watch", "Weather observations", "Keep an even pace as you switch between words and digits.", "At 7 the grass was white with frost. The sky was clear.|By noon the snow had melted on the sunny side of the barn.|I saw 3 bright flashes before the rain began.|The wind blew from the west and bent the tall grass.|After lunch I measured 2 inches of snow on the bench.|A line of dark clouds covered the moon just before bed."),
    ("Dear friend", "Friendly letters", "Use the opposite hand for Shift when you type a name.", "Dear Sam, thank you for the seeds. The first one just sprouted!|Dear Aunt May, I wore the scarf you made all winter.|Dear Ben, can you come over to help us build a fort?|Dear Grandma, I tried your recipe. We ate every crumb!|Dear Lily, what is it like to live so close to the sea?|Dear Max, I drew a map so you can find our new house."),
    ("Pond notebook", "Nature journal entries", "Picture each scene as you type its words in small groups.", "I sat by the pond until the frogs began to sing again.|A silver fish darted under the shadow of my hat.|A long green stem bent under the weight of a dragonfly.|I watched a turtle climb onto a log to rest in the sun.|The moon rose over the pond. I saw a second moon in the water.|I sketched a lily pad with a tiny snail on the edge."),
    ("Who came by?", "Clues and questions", "Hold Shift with your left pinky to type a question mark.", "Who left two long prints and two short ones in the snow?|The bark has little holes in a row. Was a bird here?|I found a pile of empty shells. Who ate all the nuts?|Did a deer leave those split hoof marks in the mud?|A gray feather drifted down. Can you spot the owl?|Who made a tunnel from the garden to the field?"),
    ("On the trail", "Expedition journal", "Give each repeated letter its own tap in words like hill.", "We left the little cabin with 2 maps and a bag of apples.|At the foot of the hill we stopped to check our compass.|The bridge was gone, so we followed the river upstream.|We found a narrow path between two mossy cliffs.|From the top we could see the whole lake below us.|That night I drew our route on the last page of my book."),
    ("A seed grows", "Events in order", "Look ahead to the next word when you finish a long one.", "First I filled a small clay pot with dark soil.|Next I made a hole and dropped a bean into it.|After 5 days a green hook appeared above the soil.|By the next morning the tiny stem had stood up straight.|A week later I tied the tall plant to a wooden stick.|At last we picked a bean pod and counted the seeds."),
    ("What changed?", "Cause and effect", "Type up to the comma, tap Space once and keep going.", "The rain filled the ditch, so we took the longer path.|The sun warmed the roof, and the icicles began to drip.|A gust caught my kite, and it sailed over the fence.|The path was wet, so I left my muddy shoes by the door.|We put a cover over our tent, and the floor stayed dry.|The bus was late, so we had time for one more story."),
    ("The bookshop cat", "Short fantasy stories", "Read the whole line first. Keep the little words light.", "The shop cat slept on a book and woke up in the story.|A mouse in a velvet coat offered him a cup of tea.|The cat turned the page with the tip of his tail.|A ship sailed out of the book and into his water dish.|At sunset the cat climbed back through a picture frame.|The next day he found a tiny crown tucked in his bed."),
    ("Treasure map", "Map directions", "Let each number and direction form a short typing group.", "Start at the gate with a silver fox on each post.|Take 12 steps to the east and look for a crooked tree.|Turn left at the well. Count 4 stones along the wall.|Can you find a small red mark on the fourth stone?|Look under the bench where the two paths meet.|Open the box and share the 8 gold coins with your crew."),
    ("Lantern night", "Festival descriptions", "Use both hands for capitals and keep the spaces even.", "On Friday we hung paper lanterns from the maple trees.|Each child carried a bell to ring at the start of the song.|A boy in a green cap played a tune on a wooden flute.|The smell of warm bread drew us to a little yellow tent.|Can you see my red lantern beside the big blue one?|We counted 50 tiny lights on the walk back home."),
    ("The night train", "Names in a short story", "Switch Shift hands as you type the names in the story.", "Fox and Bear took the night train to Lake Pine.|Bear saw a tiny light moving in the woods.|Fox waved at the light from the train window.|The light blinked twice, then it grew brighter.|At the next stop, an owl stepped on the train.|It was Pip with a lamp and three warm pies!"),
    ("Good neighbors", "Kindness in action", "Notice the apostrophe. Tap it gently with your right pinky.", "We cleared the snow from our neighbor's front steps.|I put a note in Bear's lunch to make him smile.|Let's carry these bags to the kitchen for Grandma.|Our class filled a box with books for the children's room.|I'll save you a seat beside me at the puppet show.|The little boy couldn't reach the shelf, so I helped him."),
    ("Castle quest", "Short game scenes", "Let punctuation set your pace. Take turns with Shift.", "The gate is locked! Did we pick up the silver key?|I have 3 gems. How many more do we need for a boat?|Quick, jump! The last stone is sinking into the lake.|We made it! The flag is ours. Let's wave it from the tower.|The dragon is asleep. Can we tiptoe past its tail?|I'll turn the wheel. You pull the rope. Ready?"),
    ("Riddle time", "Riddles in two sentences", "Give the question mark a clean tap before you move on.", "I have hands but no fingers. Can I tell you the time?|I have teeth but never bite. What untangles your hair?|I get wetter as I dry you. Do you know what I am?|I follow you on sunny days. Can you step on my head?|I have 88 keys. Can you play a tune on me?|I have a spine and lots of pages. What am I?"),
    ("The missing pie", "Clues and reactions", "Check each short sentence for a capital and an ending.", "The pie is gone! Who took it from the kitchen?|Look, a trail of crumbs! It leads to the back door.|Did the dog take it? His paws are clean and dry.|Wait! I can smell apples. Let's peek around the corner.|There's Dad! He has a pie and 4 plates on a tray.|Mystery solved! We're having a picnic on the porch."),
    ("My practice plan", "Goals and reflection", "Find F and J by touch before you start each new line.", "My goal is to type 5 words in a row. I can do it!|I missed a key. I'll slow down and try that word again.|Can I type my name without looking down? Let's try!|I typed a whole line! Now I'll check the capital letters.|My hands need a rest. I'll stretch and come back later.|I found the tricky key. Tomorrow I'll try a longer story."),
    ("Our own story", "Fluent mixed passages", "Keep a steady rhythm. Finish the last word as carefully as the first.", "Which story shall we tell? Let's write one of our own!|Once we found a blue door in a tree. It had 2 locks.|I had one key. Bear had another. Would they both fit?|Click! The door swung open, and a tiny train rolled out.|All aboard! We climbed in. Our trip began at sunset.|How did it end? We saved the last page for you!"),
]
TYPING["fox"].extend(_keys(*row) for row in EXTENDED_TYPING)


# The first and last prompts double as short guided examples in Learn first.
BEAR_TYPING = [
    # 31–40. Read a pair of words and look for a familiar group of keys.
    ("Rhyme time", "Words that rhyme", "Type the first word. See which keys you use again.",
     "red bed|wet pet|big pig|hot pot|fat cat|snug bug|sad dad|tan van"),
    ("Moon and boots", "Double o", "Lift your right ring finger a little between taps on O.",
     "my book|a cool day|the moon|good job|a pool|wood box|look up|my boots"),
    ("Bee tree", "Double e", "Tap E twice with your left middle finger.",
     "a bee|green peas|my feet|a seed|three trees|see me|a jeep|we meet"),
    ("Fish shop", "The sh pair", "Tap S with your left ring finger and H with your right pointer.",
     "a fish|my ship|the shop|a shell|a dish|a wish|wash up|my shoe"),
    ("Duck pond", "The ck ending", "Tap C with your left middle finger. Then tap K with your right.",
     "a duck|my sock|a rock|a black cat|a red truck|pick it up|a lock|a stick"),
    ("This and that", "The th pair", "Use your two pointers. Tap T on the left and H on the right.",
     "this hat|that bug|the sun|the path|this one|that fox|the bath|the bus"),
    ("Stop and spin", "Words with st and sp", "After S, use your left pointer for T or your right pinky for P.",
     "stop here|spin it|stay put|a star|a spot|a step|a spoon|stand up"),
    ("Little buzz", "Double letters", "Give each pair of matching letters two taps on the same key.",
     "a bell|a doll|a buzz|an egg|a hill|a kiss|a mess|a red ball"),
    ("Fox quiz", "Q, X and Z", "Use your left pinky for Q and Z. Use your left ring finger for X.",
     "a quiz|six eggs|zip up|a quick fox|a big box|a zebra|a quilt|at the zoo"),
    ("On the move", "Three words in a row", "Read all three words. Tap the space bar once in each gap.",
     "run to me|jump the log|dig a pit|hop to it|sit by me|get the map|win a game|go up high"),

    # 41–50. Use one Shift key at a time, then write little sentences.
    ("Meet Ben", "Right Shift", "Hold right Shift with your pinky. Type the first letter and let go.",
     "Ben|Sam|Eve|Ava|Dan|Vic|Zoe|Gus"),
    ("Meet Kim", "Left Shift", "Hold left Shift for the first letter on the right. Let go for the rest.",
     "Kim|Jo|Max|Pip|Lou|Ned|Uma|May"),
    ("All about me", "Capital I", "Hold left Shift and tap I. Let go before you tap the space bar.",
     "I am|I see|I go|I sit|I hop|I run|I dig|I win"),
    ("Buddies", "Two names", "Hold Shift for each name. Type and in small letters.",
     "Jo and Bo|Fox and Bear|Sam and Max|Ava and Kim|Ben and Gus|Zoe and Pip"),
    ("One little word", "The period key", "Start with a capital. Tap the period below L with your right ring finger.",
     "Go.|Hop.|Run.|Sit.|Jump.|Stop.|Look.|Wait."),
    ("Pet tricks", "Two words and a period", "Use one space. Put the period right after the last letter.",
     "Sit up.|Roll over.|Come in.|Run back.|Hop down.|Get it.|Stay here.|Stand up."),
    ("Yes I can", "I can sentences", "Type I with Shift. Leave a space on each side of can.",
     "I can run.|I can swim.|I can dig.|I can read.|I can sing.|I can kick.|I can jump.|I can sit."),
    ("At the farm", "Animals in action", "Read the animal name first. Save a tap for the period.",
     "A pig digs.|A duck swims.|A cow eats.|A dog runs.|A hen sits.|A cat naps."),
    ("Paint pots", "Color sentences", "Look at the color word. Type it one letter at a time.",
     "It is red.|It is blue.|It is pink.|It is green.|It is black.|It is gold."),
    ("Game on", "Short action sentences", "Start each line with a capital. Keep the spaces even.",
     "We can play.|I get a gem.|We find a key.|I hit the ball.|We run fast.|I win the game."),

    # 51–60. Reach for numbers, come home, and mix digits with words.
    ("Up to five", "Digits 1 to 5", "Reach up with your left hand. Use your pointer for both 4 and 5.",
     "12|23|34|45|54|43|32|21"),
    ("Over to zero", "Digits 6 to 0", "Use your right pointer for 6 and 7. Reach up with your pinky for 0.",
     "67|78|89|90|09|98|87|76"),
    ("Hand to hand", "Number pairs", "Use one hand for each digit. Find the bumps on F and J again.",
     "16|27|38|49|50|61|72|83|94|05"),
    ("Count the pets", "One digit and a word", "Type the number. Tap a space before the pet.",
     "1 cat|2 dogs|3 fish|4 pups|5 hens|6 bugs|7 ducks|8 pigs"),
    ("Toy shelf", "Counts up to ten", "Use your pinkies for 1 and 0. Keep them together in 10.",
     "10 cars|9 balls|8 tops|7 dolls|6 kites|5 drums|4 trains|10 blocks"),
    ("Bus stop", "Capital letters and digits", "Let go of Shift after the big letter. Use a space before the number.",
     "Bus 3|Van 7|Stop 1|Gate 4|Bus 8|Van 2|Stop 9|Gate 5"),
    ("Find my page", "Two digits after a word", "Read both digits. Type them side by side after the space.",
     "Page 12|Page 18|Page 20|Page 14|Page 10|Page 16|Page 11|Page 15"),
    ("Number rhymes", "Numbers and rhyming words", "Say the rhyme. Use the top row for the number and a thumb for each space.",
     "1 bun|2 in blue|3 in a tree|4 by the door|5 in a hive|6 sticks|8 by a gate|10 in a pen"),
    ("Look up", "I see and a count", "Tap a space before the number and one more after it.",
     "I see 2 owls.|I see 5 bats.|I see 1 jet.|I see 4 birds.|I see 3 kites.|I see 9 stars."),
    ("Move and count", "Numbers in directions", "Reach up for the digit, then come home to finish the last word.",
     "Hop 3 times.|Run 6 laps.|Clap 4 times.|Take 10 steps.|Do 2 jumps.|Tap 8 keys."),

    # 61–70. Try one new mark at a time, then choose the right ending.
    ("Is it me?", "Question marks", "Hold left Shift and tap the slash key next to the period for a question mark.",
     "Me?|You?|Now?|Here?|This?|Why?|When?|Who?"),
    ("Guess the pet", "Is it questions", "Type Is with one capital. Hold left Shift and tap slash at the end.",
     "Is it a cat?|Is it a dog?|Is it a rat?|Is it a fish?|Is it a bird?|Is it a frog?"),
    ("Can we play?", "Can we questions", "Keep your thumb ready for the spaces. End with a question mark.",
     "Can we go?|Can we hop?|Can we swim?|Can we run?|Can we play?|Can we sing?"),
    ("Hooray!", "Exclamation marks", "Hold right Shift and tap 1 with your left pinky to make !",
     "Wow!|Yay!|Go!|Yes!|Zoom!|Jump!|Fun!|Pop!"),
    ("Cheer squad", "Two-word cheers", "Use Shift twice. Once for the big letter and once for the last mark.",
     "Good job!|Nice try!|Well done!|Go team!|Great kick!|You win!|Big jump!|High five!"),
    ("Snack lists", "The comma key", "Tap the comma below K with your right middle finger. Then tap a space.",
     "ham, eggs, jam|peas, ham, corn|milk, bread, jam|fish, rice, peas|nuts, milk, figs|jam, tea, toast"),
    ("Say hello", "Commas before names", "Tap comma and space. Hold Shift for the first letter of the name.",
     "Hi, Mom.|Hello, Dad.|Hi, Fox.|Hi, Bear.|Hello, Max.|Hi, Sam."),
    ("Your turn", "Names and calls", "Put the comma right after the name. End the call with Shift and 1.",
     "Max, sit!|Jo, look!|Ben, run!|Kim, jump!|Pip, come!|Sam, go!"),
    ("Yes or no", "A comma and a period", "Type Yes or No. Tap comma and space before the next word.",
     "Yes, I can.|No, I did not.|Yes, we do.|No, it is wet.|Yes, it is.|No, not yet."),
    ("How does it end?", "Three sentence endings", "Peek at the last mark. Use Shift for ? and ! but leave it up for a period.",
     "Did we win?|We won!|I see you.|Can I go?|It is my turn.|Off we go!"),

    # 71–80. Keep short words together as the lines grow.
    ("Whose hat?", "Apostrophe and s", "The apostrophe is next to the semicolon. Tap it with your right pinky, then add s.",
     "Ben's hat|Mom's bag|Dad's cap|Fox's pen|Jo's cup|Bear's map"),
    ("Pet things", "Pets and their things", "Type the animal word. Tap the apostrophe and s before you tap space.",
     "the dog's bed|the cat's toy|the bird's nest|the hen's egg|the pup's ball|the pig's pen"),
    ("How I feel", "Typing I'm", "Hold left Shift for I. Let go, tap the apostrophe, then tap M.",
     "I'm glad.|I'm hot.|I'm cold.|I'm happy.|I'm sad.|I'm fine."),
    ("What is it?", "Typing It's", "Put the apostrophe between t and s. Keep all four taps together.",
     "It's a bug.|It's a ship.|It's a bat.|It's a bus.|It's a kite.|It's a cub."),
    ("Come along", "Typing Let's", "Type Let, tap the apostrophe and add s. Finish with a big cheer.",
     "Let's go!|Let's dig!|Let's play!|Let's sing!|Let's run!|Let's hop!"),
    ("In the yard", "Words ending in ing", "Finish ing with three taps. Use your right hand for I and N and your left for G.",
     "I am digging.|I am jumping.|I am running.|I am hiding.|I am kicking.|I am waving."),
    ("Toy hunt", "Place words", "Find the little words in, on or by. Give each word its own space.",
     "Look in the box.|Look on the rug.|Look by the bed.|Look in the bag.|Look on the mat.|Look by the tub."),
    ("Two of a kind", "Joining words with and", "Keep a space on both sides of and. Type the last word before the dot.",
     "I hop and skip.|We run and jump.|I sing and clap.|We sit and read.|I kick and run.|We dig and pat."),
    ("What a sight!", "Describing words", "Look for the word that tells what kind. Read it once before you type.",
     "What a big bug!|What a fun game!|What a tall hat!|What a fast pup!|What a tiny ant!|What a wet dog!"),
    ("Can you find it?", "Questions about things", "Read the last two words as a pair. Hold left Shift and tap slash to finish.",
     "Is it my hat?|Can I see the map?|Is that a fox?|Did you get a key?|Can we find it?|Is it in a box?"),

    # 81–90. Copy a whole thought or two short lines at a steady pace.
    ("Snowy trail", "Winter sentences", "Find the word snow. Reach up for both O and W.",
     "We play in snow.|My boots hit the snow.|A fox runs in the snow.|Snow is on my hat.|I see snow on a log.|The snow is soft."),
    ("A lantern walk", "Lights and numbers", "Check the number, then find the home keys to finish the line.",
     "I see 6 lights.|We pass 3 tall trees.|I count 2 red lamps.|We see 10 soft lights.|I hear 5 tiny bells.|We take 4 steps."),
    ("On the ice", "Names in sentences", "Look for a name in the middle. Hold Shift just for its first letter.",
     "I see Pip skate.|A hat flies past Kim.|We wave to Joy.|My sled is by Max.|I see Fox and Bear.|We clap for Mia."),
    ("Off to the zoo", "Q, X and Z in sentences", "Let your left pinky reach up to Q and down to Z. Use your ring finger for X.",
     "A fox is quick.|I see six ducks.|A zebra eats grass.|Is the cub quiet?|We see a fox at the zoo.|Quick, a fox!"),
    ("Snack time", "Apostrophes in sentences", "Find the little mark inside a word. Leave out the spaces on both sides of it.",
     "It's my snack!|Is that Mom's cup?|Let's eat some grapes.|I'm glad we have jam.|I see Dad's red mug.|It's a red apple."),
    ("Blue team", "Names and cheers", "Watch the comma. Use a single space after it and check the last mark.",
     "Fox, kick it!|Go for it, Bear!|Sam, can you run?|Nice catch, Ben!|Can you jump, Jo?|Yes, we did it!"),
    ("Trail of clues", "Directions with numbers", "Read up to the number. Tap it and finish the rest of the clue.",
     "Go past 2 logs.|Take 6 steps to X.|Look for 3 red rocks.|Hop over 1 big log.|Find 4 blue flags.|Turn at gate 5."),
    ("Tiny tales", "Two short sentences", "After the first period, tap a space. Use Shift for the next capital.",
     "I hid. Max ran.|A cat sat. A dog ran.|It is hot. We swim.|A bug flew. I ran.|It is wet. We go in.|I dig. I find it."),
    ("Ask and tell", "A question and an answer", "Pause at the question mark. Tap a space and start the answer with a capital.",
     "Who ran? I did.|Is it big? It is tiny!|Can we go? Yes!|Where is it? In my bag.|Did you win? I did!|Is it wet? No!"),
    ("Key champ", "Mixed mini adventures", "Read both parts. Keep a steady beat and take care with the last mark.",
     "I got 2! Did you?|A key! Is it for me?|I see a box. It's red!|We got 3 stars. We win!|Look, a map! Let's go!|I did it! I win!"),
]
TYPING["bear"].extend(_keys(*row) for row in BEAR_TYPING)


# Teach longer prompts with short complete phrases. Keep quotes,
# punctuation and word groups intact.
TYPING_WARMUPS = {
    32: ("ship to shore", "a short chat"),
    46: ("red, blue, gold", "sky, sea, sand"),
    47: ("Fox, look up!", "Good night, Lily."),
    48: ("Who can help?", "Can I play?"),
    49: ("What a big kite!", "We made it!"),
    50: ('"Hi," said Jo.', 'Ben said, "Run!"'),
    51: ("Room 24 is open.", "Find page 81."),
    52: ("A pen is $1.25.", "I saved $3.75."),
    53: ("At 9:15 we read.", "Meet at 4:25."),
    54: ("Meet on 3/12.", "Due on 4/21."),
    55: ("December 8, 2030", "August 10, 2035"),
    56: ("12 + 8 = 20", "90 - 44 = 46"),
    57: ("A pet (a cat)", "My dog (Max)"),
    58: ("Gate B-12", "Bus R-5"),
    59: ("Fold the paper.", "Open it up."),
    60: ("Is it cold?", "Yes, it is."),
    61: ("five fluffy foxes", "misty mornings"),
    62: ("a small red boat", "out of sight"),
    63: ("a rabbit hops", "the duck dives"),
    64: ("2 cups of flour", "1 cup of milk"),
    65: ("I ran, and I won.", "I ate, so I grew."),
    66: ("Turn right.", "Go 8 steps."),
    67: ("We have 15.", "We need 5 more!"),
    68: ("Fox, thank you.", "Bear, thanks!"),
    69: ('He said, "Hi!"', 'I said, "Hello!"'),
    70: ("Hi, Bear!", "Dinner is ready."),
    71: ("your library book", "by the front door"),
    72: ("Fold the paper.", "Open the fan!"),
    73: ("Meet at 9.", "Lunch is at 12."),
    74: ("2 inches of snow", "3 bright flashes"),
    75: ("Dear Aunt May,", "Love, Fox"),
    76: ("by the pond", "a silver fish"),
    77: ("Who left prints?", "Was it a deer?"),
    78: ("a little cabin", "over the hill"),
    79: ("First, plant it.", "Now watch it!"),
    80: ("I ran, so I won.", "I hid, so he won."),
    81: ("a bookshop cat", "a tiny crown"),
    82: ("12 steps east", "4 stones north"),
    83: ("Friday evening", "Lantern Night"),
    84: ("Fox and Bear", "Pip had pies."),
    85: ("Bear's lunch", "Let's help!"),
    86: ("Quick, jump!", "Did we win?"),
    87: ("I have 88 keys.", "What am I?"),
    88: ("The pie is gone!", "Who took it?"),
    89: ("I can do it!", "I'll try again."),
    90: ("Once upon a time", "Is this the end?"),
}


def _key_tip(ch):
    """Give the child a physical cue for a standard US QWERTY keyboard."""
    if ch == " ":
        return SPACE
    base = {"?": "/", "!": "1", ":": ";", '"': "'", "$": "4", "+": "=",
            "(": "9", ")": "0"}.get(ch, ch.lower())
    fingers = {
        "left pinky": "1qaz", "left ring finger": "2wsx", "left middle finger": "3edc",
        "left pointer": "45rtfgvb", "right pointer": "67yuhjnm", "right middle finger": "8ik,",
        "right ring finger": "9ol.", "right pinky": "0-=p;'/",
    }
    finger = next(name for name, keys in fingers.items() if base in keys)
    name = {",": "comma", ".": "period", "/": "slash", "'": "apostrophe",
            "-": "dash", ";": "semicolon", "=": "equals"}.get(base, base.upper())
    side = "right" if finger.startswith("left") else "left"
    shift = f"Hold {side} Shift. " if ch != base else ""
    return f"{shift}Tap {name} with your {finger}."


def _hunt(kid, drill, history, count):
    """Cover unpracticed keys first. Fox visits all 26 letters in five prompts."""
    _, skill, _, pool = HUNTS[drill - 1]
    seen = Counter(ch for event in history for ch in event["question"]["prompt"])
    size = 1 if kid == "bear" else (6 if drill == 1 else 2)
    items, deck = [], []
    for _ in range(count):
        if not deck:
            deck = random.sample(pool, len(pool))
            deck.sort(key=lambda ch: seen[ch])
        target = "".join(deck[:size])
        del deck[:size]
        hint = _key_tip(target[0])
        if len(target) > 1:
            hint += " Then move to the next key."
        items.append(_question(target, target, hint, kind="typing", skill=skill,
                               drill=drill, caseSensitive=drill == 4))
    return items


def _key_weights(history):
    """Prioritize recurring trouble while letting successful practice retire it."""
    seen, misses = defaultdict(float), defaultdict(float)
    failures, clean = Counter(), Counter()
    for index, event in enumerate(history):
        weight = 0.5 ** (index / 25)
        for ch in event["question"]["prompt"]:
            seen[ch] += weight
        for ch in set(event["question"]["prompt"]):
            if not failures[ch] and not event.get("missed", {}).get(ch):
                clean[ch] += 1
        for ch, n in event.get("missed", {}).items():
            if n:
                failures[ch] += 1
                misses[ch] += weight * min(n, 3)
    return {ch: (n / (2 + seen[ch])) * min(4, failures[ch]) / (1 + clean[ch])
            for ch, n in misses.items() if clean[ch] < 4 and n / (2 + seen[ch]) >= 0.04}


def _tricky(kid, weights):
    ch = random.choices(list(weights), weights=list(weights.values()))[0]
    partner = random.choice("asdfjkl")
    if ch == " ":
        target = partner + " " + random.choice("asdfjkl")
    else:
        target = random.choice((partner + ch, ch + partner))
        if kid == "fox":
            target += ch
    return _question(target, target, _key_tip(ch))


def drills(kid, subject):
    return [dict(id=i, title=title, skill=skill)
            for i, (title, skill, _) in enumerate(DRILLS[kid, subject], 1)]


def levels(kid, subject):
    result = [dict(id=i, title=title, skill=skill)
              for i, (title, skill, _) in enumerate(TRACKS[subject][kid], 1)]
    if kid == "bear" and subject == "math":
        for item, (_, _, topic, _) in zip(result[39:], BEAR_MATH):
            item["topic"] = topic
    if kid == "fox" and subject == "math":
        for item, (_, _, topic, _) in zip(result[30:], EXTENDED_MATH):
            item["topic"] = topic
    if subject == "typing":
        lessons = EXTENDED_TYPING if kid == "fox" else BEAR_TYPING
        warmups = TYPING_WARMUPS if kid == "fox" else {}
        for item, (_, _, hint, targets) in zip(result[30:], lessons):
            examples = targets.split("|")
            pair = warmups.get(item["id"], (examples[0], examples[-1]))
            item.update(topic="fluency", coach=hint, samples=list(pair))
    return result


def _choices(answer, level):
    """Keep the other two options close enough to invite a careful count."""
    # Count lessons use a positive range. Subtraction can go down to zero.
    low = 1 if level in (1, 2, 22, 23) else 0
    high = 5 if level in (1, 3, 4, 9, 10, 11, 12) else 10 if level <= 21 else 20
    step = 1
    if level in (74, 75, 76, 77):
        # Keep all three answers on the same skip-counting path.
        step, high = {74: (2, 20), 75: (2, 30), 76: (5, 50), 77: (10, 100)}[level]
    elif 78 <= level <= 85:
        high = {79: 5, 80: 9}.get(level, 50)
    elif 49 <= level <= 58 or 61 <= level <= 63 or level in (45, 46, 69, 72, 73):
        high = 10
    pool = [answer + d * step for d in (-3, -2, -1, 1, 2, 3) if low <= answer + d * step <= high]
    if level in (78, 83, 84):
        # Include a tens error as well as a ones error.
        tens = [n for n in (answer - 10, answer + 10) if 0 <= n <= high]
        options = [answer, random.choice(tens), random.choice(pool)]
    else:
        options = [answer] + random.sample(pool, 2)
    random.shuffle(options)
    return [str(n) for n in options]


def _new(kid, subject, lesson, key_weights):
    source, level = lesson
    track = DRILLS[kid, subject] if source == "drill" else TRACKS[subject][kid]
    _, skill, factory = track[level - 1]
    q = _tricky(kid, key_weights) if key_weights and lesson == ("drill", 9) else factory()
    if subject == "typing" and any(ch.isupper() for ch in q["prompt"]):
        q["caseSensitive"] = True
    if kid == "bear" and subject == "math" and "choices" not in q:
        q["choices"] = _choices(int(q["answer"]), level)
    return dict(q, kind=subject, skill=skill, **{source: level})


def _fact(q):
    if q.get("kind") == "chess":
        # A shared prompt or target square can belong to different diagrams.
        board = tuple(sorted(q.get("board", {}).items()))
        return q["level"], q.get("piece"), q.get("from"), board, q["prompt"], q["answer"]
    v = q.get("visual", {})
    if v.get("type") == "fraction":
        return "fraction", q["level"], q["prompt"], tuple(map(tuple, v["parts"])), q["answer"]
    if q.get("kind") == "reading":
        return q.get("level"), q["prompt"], q["answer"]
    if v.get("type") == "workbook":
        # Different objects can illustrate the same fact. The group sizes and
        # the unknown part distinguish pictures with identical instructions.
        a, b = v["a"], v.get("b")
        if v["page"] == 4:
            a, b = sorted((a, b))
        return "workbook", v["page"], a, b, v.get("missing")
    # "Which number is biggest?" depends on all three choices. For other
    # questions, distracting answers do not change the identity of the fact.
    options = tuple(sorted(q.get("choices", []))) if q["prompt"].startswith("Which number") else ()
    return q["prompt"], q["answer"], options


def recurring(history):
    """Most persistent misses first. Two clean recalls retire a priority fact."""
    records = defaultdict(list)
    for event in history:  # most recent first
        key = (event["question"].get("kind"), _fact(event["question"]))
        if len(records[key]) < 8:
            records[key].append(event)
    priorities = []
    for group in records.values():
        errors = sum(not event["correct"] for event in group)
        if errors >= 2 and not (group[0]["correct"] and group[1]["correct"]):
            priorities.append((errors / (1 + int(group[0]["correct"])), group[0]["question"]))
    priorities.sort(key=lambda item: item[0], reverse=True)
    return [q for _, q in priorities]


def _review(history, frontier):
    """Return due facts and weights for drawing fresh practice on weak skills."""
    def source(q):
        # Follow a missed mixed workbook picture with its specific skill.
        if "drill" in q:
            return "drill", q.get("visual", {}).get("page", q["drill"])
        return "level", q["level"]

    facts = defaultdict(list)
    attempts, errors = defaultdict(float), defaultdict(float)
    now = time.time()
    for position, event in enumerate(history):
        q = event["question"]
        if "flash" in q:
            facts[_fact(q)].append((position, event))
            continue
        if q.get("level", 0) > frontier:
            continue
        lesson = source(q)
        facts[_fact(q)].append((position, event))
        weight = 0.5 ** (position / 35)
        attempts[lesson] += weight
        if not event["correct"]:
            errors[lesson] += weight

    # Each correct recall extends the interval. A fact can be due by either
    # elapsed time or intervening work, including during a long practice day.
    intervals = [(5, 1800), (25, 21600), (70, 86400), (175, 259200)]
    missed, due = [], []
    for records in facts.values():
        position, latest = records[0]
        q = latest["question"]
        streak = next((i for i, (_, r) in enumerate(records) if not r["correct"]), len(records))
        if not streak:
            missed.append(q)
            continue
        gap, seconds = intervals[min(streak, len(intervals)) - 1]
        priority = max(position / gap, (now - latest["at"]) / seconds)
        if priority >= 1:
            due.append((priority, q))
    due.sort(key=lambda pair: pair[0], reverse=True)
    # Very old misses can decay to zero when reviewing the full history.
    weak = {lesson: n / (attempts[lesson] + 1) for lesson, n in errors.items() if n > 1e-12}
    priority = [q for q in recurring(history) if q.get("level", 0) <= frontier and _fact(q) in facts]
    for q in priority:
        if "flash" not in q:
            lesson = source(q)
            weak[lesson] = weak.get(lesson, 0) + 1
    first = {_fact(q) for q in priority}
    return priority + [q for q in missed + [q for _, q in due] if _fact(q) not in first], weak


def _fox_mix(frontier, timed):
    # Every group of five contains all four operations. Most prompts still
    # practice addition/subtraction, even when bigger products are introduced.
    times = random.choice((12, 12, 12, 5, 6, 7, 8))
    divide = 13
    if timed:
        extra = random.choice((1, 2))
    else:
        extra = random.choice((3, 3, 4))
        if frontier >= 13 and random.random() < 0.4:
            if random.choice((True, False)):
                times = 9
            else:
                divide = random.choice((10, 11))
    def slot(drill, facts, extended):
        # Preserve all four operations. Only short facts belong on a timer.
        choices = [n for n in facts + (() if timed else extended) if n <= frontier]
        if choices and random.random() < 0.7:
            return "level", random.choice(choices)
        return "drill", drill

    product = slot(times, (31, 34, 35, 36, 37, 38, 46, 48, 51, 52, 53, 54, 56, 57, 58, 59),
                   (40, 55, 60, 66, 71, 72, 73, 74, 75, 81, 83, 85))
    quotient = slot(divide, (43, 44, 45, 47, 49, 61, 62, 63, 64, 65),
                    (41, 42, 67, 68, 76, 77, 78, 79, 80))
    return [("drill", 1), ("drill", 2), ("drill", extra), product, quotient]


def _mixed_lesson(level, count, history):
    """Balance the skills in each cumulative round, including on replays."""
    skill = MATH["fox"][level - 1][1]
    retry = next((q for q in recurring(history) if q.get("level") == level), None)
    items = []
    while len(items) < count:
        if level in (50, 69):
            tables = (2, 3, 4, 5, 10) if level == 50 else ALL_TABLES
            if retry:
                # Rebuild the whole family around the fact that needs practice.
                first, sign, second = retry["prompt"].split()[:3]
                if sign == "÷":
                    a, b = int(second), int(retry["answer"])
                else:
                    a, b = int(first), int(retry["answer"] if second == "?" else second)
            else:
                a, b = random.sample(tables, 2)
            whole = a * b
            hint = "Swap the factors to get the same total. Check by dividing."
            batch = [_times(a, b, hint), _times(b, a, hint),
                     _quotient(whole, a), _quotient(whole, b),
                     _question(f"{a} × ? = {whole}", b, f"Divide the whole by {a}.")]
        elif level == 70:
            a, b = random.sample(ALL_TABLES, 2)
            batch = [_small(18), _small(18, True), _times(a, b, TABLE_HINT[b]),
                     _divide_by(a), _mixed_digits(2)]
        else:
            batch = [_garden(random.choice((True, False))), _spending(True),
                     _packing(random.choice((True, False))), _sharing(True),
                     _two_steps(random.choice(("plus", "minus", "share")))]
        if level in (70, 90):
            # Keep the other four skills represented when revisiting a miss.
            for i, q in enumerate(batch):
                q["slot"] = i
            if retry and "slot" in retry:
                batch[retry["slot"]] = deepcopy(retry)
        retry = None
        random.shuffle(batch)
        items.extend(dict(q, skill=skill, level=level, kind="math") for q in batch)
    return items[:count]


def _include_retry(kid, subject, mode, level, history, items):
    """Bring back one persistent miss without changing a lesson's scope."""
    for q in recurring(history):
        if mode == "level":
            if q.get("level") != level:
                continue
        elif mode == "drill":
            if q.get("drill") != level:
                continue
        elif q.get("level", 0) > level:
            continue
        elif "level" not in q and (kid, subject) != ("fox", "math"):
            continue
        slots = list(range(len(items)))
        if mode == "mix" and kid == "fox" and subject == "math":
            # Replace like with like so the mix still covers all four signs.
            parts = q["prompt"].split()
            if len(parts) != 3 or parts[1] not in ("+", "−", "×", "÷"):
                continue
            slots = [i for i, item in enumerate(items) if f" {parts[1]} " in item["prompt"]]
        if not slots:
            continue
        if not any(_fact(item) == _fact(q) for item in items):
            retry = deepcopy(q)
            if "choices" in retry and retry.get("visual", {}).get("page") != 4:
                random.shuffle(retry["choices"])
            items[random.choice(slots)] = retry
        break


def generate(kid, subject, mode, level, history, count):
    """Level is a drill ID in drill mode, otherwise a lesson ID or frontier."""
    if mode not in ("level", "review", "mix", "timed", "drill"):
        raise ValueError("Unknown practice mode")
    track = TRACKS[subject][kid]
    if mode == "drill":
        if not 1 <= level <= len(drills(kid, subject)):
            raise ValueError("Unknown drill")
    elif not 1 <= level <= len(track):
        raise ValueError("Unknown level")

    if subject == "typing" and mode == "drill" and level <= len(HUNTS):
        return _hunt(kid, level, history, count)

    if kid == "fox" and subject == "math" and mode == "level" and level in (50, 69, 70, 90):
        return _mixed_lesson(level, count, history)

    if kid == "bear" and subject == "math" and mode == "level" and level == 90:
        return _story_round(level, history, count)

    if kid == "bear" and subject == "math" and mode == "drill" and level in (10, 11):
        return _picture_sums(level, history, count)

    if kid == "bear" and subject == "math" and (mode, level) in (("drill", 9), ("level", 39)):
        retry = next((q for q in recurring(history) if q.get("visual", {}).get("type") == "workbook"
                      and q["visual"]["page"] in range(1, 9)), None)
        items = []
        while len(items) < count:
            pages = random.sample(range(1, 9), min(5, count - len(items)))
            if retry and retry["visual"]["page"] not in pages:
                pages[random.randrange(len(pages))] = retry["visual"]["page"]
            for page in pages:
                q = retry if retry and retry["visual"]["page"] == page else _workbook(page)
                item = dict(q, kind="math", skill=BEAR_DRILLS[page - 1 if mode == "drill" else 8][1])
                item.pop("drill" if mode == "level" else "level", None)
                item[mode] = level
                items.append(item)
            retry = None
        return items

    if kid == "fox" and subject == "math" and mode == "drill" and level in (1, 2):
        # A full worksheet samples distinct facts without replacement, including
        # zero operands. Every subtraction is the inverse of a single-digit sum.
        facts = [(a, b) for a in range(10) for b in range(10)]
        items = []
        while len(items) < count:
            random.shuffle(facts)
            for a, b in facts[:count - len(items)]:
                q = _calc(a, b) if level == 1 else _calc(a + b, b, True)
                items.append(dict(q, drill=level, kind=subject, skill=MATH_DRILLS[level - 1][1]))
        return items

    pending, weak = _review(history, level) if mode == "review" else ([], {})
    keys = _key_weights(history) if subject == "typing" and mode in ("review", "drill") else {}
    available = [("level", i) for i in range(1, level + 1)
                 if mode != "timed" or "story" not in track[i-1][1].lower()]
    deck, items = [], []
    recent = [_fact(event["question"]) for event in reversed(history[:2])]
    for i in range(count):
        # Alternate exact recall, a new example of a difficult skill and
        # cumulative practice. A new learner simply gets a shuffled mix.
        if i % 3 == 0 and pending:
            q = deepcopy(pending.pop(0))
            if "choices" in q and q.get("visual", {}).get("page") != 4:
                random.shuffle(q["choices"])
        else:
            if mode in ("level", "drill"):
                lesson = mode, level
            elif i % 5 == 1 and keys:
                lesson = ("drill", 9)
            elif i % 3 == 1 and weak:
                lesson = random.choices(list(weak), weights=list(weak.values()))[0]
            else:
                if not deck:
                    if kid == "fox" and subject == "math" and mode in ("mix", "timed"):
                        deck = _fox_mix(level, mode == "timed")
                    else:
                        deck = available.copy()
                    random.shuffle(deck)
                lesson = deck.pop()

            # Keep each block of five varied. Reset the window for the next
            # block so five-item lessons don't cycle in a fixed order on a timer.
            avoid = recent[-max(1, i % 5):]
            reserved = [_fact(q) for q in pending[:1]]
            for attempt in range(96):
                q = _new(kid, subject, lesson, keys)
                key = _fact(q)
                if key not in avoid and (attempt >= 24 or key not in reserved):
                    break
        items.append(q)
        recent.append(_fact(q))
    if history and (mode in ("level", "mix") or (mode == "drill" and subject == "math")):
        _include_retry(kid, subject, mode, level, history, items)
    # Select fresh lines but keep the narrative in reading order. Do not
    # disturb the order of review, mixed practice or timed questions.
    if (kid == "fox" and subject == "typing" and mode == "level"
            and level in (72, 73, 78, 79, 81, 82, 84, 88, 90)):
        lines = EXTENDED_TYPING[level - 31][-1].split("|")
        order = {text: i for i, text in enumerate(lines)}
        for start in range(0, count, 5):
            items[start:start + 5] = sorted(items[start:start + 5], key=lambda q: order.get(q["prompt"], 0))
    return items
