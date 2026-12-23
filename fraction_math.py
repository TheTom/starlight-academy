"""Fox's self-contained fraction lessons. Keep unreduced parts for the pictures."""
import random
from copy import deepcopy
from fractions import Fraction

from curriculum import recurring


LESSONS = [
    dict(id=i, topic=topic, title=title, skill=skill)
    for i, (topic, title, skill) in enumerate([
        ("share", "A fair share", "Sharing one whole equally"),
        ("name", "Name the shaded part", "Reading fractions of a whole"),
        ("shade", "Color the bar", "Choosing how many parts to shade"),
        ("terms", "Top and bottom", "Numerators and denominators"),
        ("locate", "Find the dot", "Reading fractions on a number line"),
        ("whole", "Finish the whole", "Finding the part that makes one"),
        ("beyond", "Past one", "Fractions greater than one"),
        ("sameBottom", "Compare paint strips", "Comparing like denominators"),
        ("orderBottom", "Line up the strips", "Ordering like denominators"),
        ("litre", "A litre of paint", "Comparing a fraction of a litre with one litre"),
        ("sameTop", "Paint bottles", "Comparing like numerators"),
        ("lines", "Match the lines", "Comparing fractions on aligned number lines"),
        ("orderTop", "Pies and bars", "Ordering like numerators"),
        ("benchmark", "Halfway or whole?", "Comparing with one half and one whole"),
        ("missing", "In between", "Finding a missing fraction in order"),
        ("left", "How much is left?", "Subtracting parts of the same size"),
        ("halves", "Build a fraction wall", "Equivalent halves and quarters"),
        ("thirds", "More ways to make thirds", "Equivalent thirds, sixths, ninths and twelfths"),
        ("fifths", "Fifths and tenths", "Matching fifths with tenths"),
        ("simplify", "Simplest form", "Grouping equal pieces to simplify a fraction"),
        ("compareUnlike", "Compare different pieces", "Comparing fractions with related denominators"),
        ("orderUnlike", "Order different pieces", "Ordering fractions with related denominators"),
        ("addLike", "Add equal pieces", "Adding fractions with the same denominator"),
        ("makeOne", "Make a whole", "Finding a missing part in smaller pieces"),
        ("addPastOne", "Add past one", "Adding like fractions to make more than one"),
        ("toMixed", "A whole and a bit", "Writing a fraction as a mixed number"),
        ("fromMixed", "Back to one fraction", "Writing a mixed number as one fraction"),
        ("addUnlike", "Add different pieces", "Adding with equivalent fractions"),
        ("subtractUnlike", "Take away different pieces", "Subtracting with equivalent fractions"),
        ("stories", "Fraction stories", "Choosing when to add or subtract fractions"),
    ], 1)
]


def _label(pair):
    return f"{pair[0]}/{pair[1]}"


def _item(model, parts, prompt, hint, answer, options, labels=None):
    """A diagram is a list of [filled sections, sections per whole] pairs."""
    if labels is None:
        labels = [_label(pair) for pair in parts]
    visual = dict(type="fraction", model=model, parts=[list(pair) for pair in parts], labels=labels)
    answer = str(answer)
    choices = [answer] + random.sample([str(v) for v in options if str(v) != answer], 2)
    random.shuffle(choices)
    return dict(prompt=prompt, hint=hint, answer=answer, choices=choices, visual=visual)


def _amount(model, parts, prompt, hint, n, d, labels=None):
    # The response should count the sections in the diagram. Keep its denominator.
    limit = 2 * d if n > d else d
    options = [f"{i}/{d}" for i in range(max(0, n - 2), min(limit, n + 2) + 1)]
    return _item(model, parts, prompt, hint, f"{n}/{d}", options, labels)


def _read(model, n, d, prompt, hint):
    # Offer one mistake counting the shaded pieces and one counting all pieces.
    # Counting the marks on a line gives d + 1. There are d intervals.
    extra = n + 1 if n == 1 else n + random.choice((-1, 1))
    return _item(model, [(n, d)], prompt, hint, f"{n}/{d}", [f"{extra}/{d}", f"{n}/{d + 1}"], [""])


def _basics(level, slot):
    d = random.choice((2, 3, 4, 5, 6, 8)) if level < 4 else random.randint(3, 10)
    n = random.randint(1, d - 1)
    picture = "pie" if slot % 2 == 0 else "bar"
    if level == 1:
        return _item("pie", [(1, d)], f"{d} friends share one pie equally. What fraction does each get?",
                     "Each friend gets one slice. Count all the equal slices for the bottom number.",
                     f"1/{d}", [f"1/{i}" for i in range(max(2, d - 2), d + 3)], [""])
    if level == 2:
        return _read(picture, n, d, "What fraction is shaded?",
                     "Count the shaded pieces for the top number. Count all the pieces for the bottom.")
    if level == 3:
        return _item("bar", [(0, d)], f"How many parts will you shade to show {n}/{d}?",
                     "The bottom number tells how many equal parts there are. The top tells how many to shade.",
                     n, range(0, d + 1), [""])
    if level == 4:
        top = slot % 2 == 0
        term = "numerator" if top else "denominator"
        hint = ("The numerator counts the shaded parts." if top else
                "The denominator counts all the equal parts in one whole.")
        return _item(random.choice(("bar", "pie")), [(n, d)], f"What is the {term} of {n}/{d}?",
                     hint, n if top else d, [n, d, d - n if d - n != n else d + 1])
    if level == 5:
        return _read("line", n, d, "Which fraction sits at the dot?",
                     "Count the equal jumps from 0 to 1. Then count just the jumps from 0 to the dot.")
    if level == 6:
        return _amount(picture, [(n, d)], f"What fraction must you add to {n}/{d} to make one whole?",
                       "Count the unshaded parts. Keep the same bottom number.", d - n, d)
    n += d
    model = "line" if slot % 2 else "bar"
    prompt = "Which fraction sits at the dot past 1?" if model == "line" else "What fraction is shaded in all?"
    return _amount(model, [(n, d)], prompt,
                   f"One whole is {d}/{d}. Keep counting the same size parts past one.", n, d, [""])


def _compare(model, parts, hint, labels=None):
    a, b = (Fraction(*pair) for pair in parts)
    sign = "<" if a < b else ">" if a > b else "="
    left, right = labels or map(_label, parts)
    prompt = f"Which sign goes in the box? {left} □ {right}"
    return _item(model, parts, prompt, hint, sign, ["<", "=", ">"], labels)


def _order(model, parts, slot, hint):
    descending = slot % 2 == 1
    way = "greatest to least" if descending else "least to greatest"
    ordered = sorted(parts, key=lambda pair: Fraction(*pair), reverse=descending)
    a, b, c = map(_label, ordered)
    options = [f"{a}, {b}, {c}", f"{b}, {a}, {c}", f"{a}, {c}, {b}", f"{c}, {b}, {a}"]
    return _item(model, parts, f"Put the fractions in order from {way}.", hint, options[0], options)


def _comparisons(level, slot, first):
    if level == 8:
        d = random.randint(3, 10)
        a, b = sorted(random.sample(range(1, d), 2))
        if first and slot < 2:
            a, b, d = [(1, 2, 5), (4, 7, 5)][slot]
        elif slot == 1:
            b += d
        elif slot == 2:
            b = a
        elif slot in (3, 4):
            a, b = b, a
            if slot == 4:
                a += d
        return _compare("bar", [(a, d), (b, d)],
                        "The paint strips have equal-size parts. Compare the counts of painted parts.")
    if level == 9:
        d = random.randint(5, 10)
        parts = [(n, d) for n in random.sample(range(1, d + 1), 3)]
        return _order("bar", parts, slot, "All the parts are the same size. Order the top numbers.")
    if level == 10:
        d = random.randint(3, 10)
        n = d if slot == 2 else random.randint(1, d - 1)
        if first and slot == 0:
            n, d = 7, 10
        parts, labels = [(d, d), (n, d)], ["1 L", f"{n}/{d} L"]
        if slot % 2:
            parts.reverse()
            labels.reverse()
        return _compare("bottle", parts, f"A full bottle holds 1 litre. That is {d}/{d} of a litre.", labels)
    if level in (11, 12, 13):
        n = random.randint(1, 6)
        parts = [(n, d) for d in random.sample(range(n + 1, 13), 3)]
        hint = "The top numbers match. More equal pieces in one whole means each piece is smaller."
        if level == 11:
            if first and slot == 0:
                parts = [(3, 5), (3, 10), (3, 8)]
            most = slot % 2 == 0
            pick = (max if most else min)(parts, key=lambda pair: Fraction(*pair))
            prompt = f"The bottles are the same size. Which has the {'most' if most else 'least'} paint?"
            return _item("bottle", parts, prompt, hint, _label(pick), list(map(_label, parts)))
        if level == 12:
            parts.sort(key=lambda pair: pair[1], reverse=slot % 2 == 0)
            if slot == 2:
                parts[1] = parts[0]
            return _compare("line", parts[:2],
                            "Start both lines at zero. The dot farther right is greater. Dots that line up are equal.")
        return _order("pie" if slot < 2 else "bar", parts, slot, hint)
    if level == 14:
        if slot % 2 == 0:
            d = random.choice((4, 6, 8, 10, 12))
            n = d // 2 if slot == 2 else random.randint(1, d - 1)
            return _compare("bar", [(n, d), (1, 2)], "Half is the middle of a whole. Compare the shaded lengths.")
        d = random.randint(3, 10)
        n = random.randint(1, d - 1) if slot == 1 else random.randint(d + 1, 2 * d - 1)
        return _compare("line", [(n, d), (d, d)], "Find the dot. Is it before, at, or past one?",
                        [f"{n}/{d}", "1"])
    if slot % 2:
        # Same number of pieces, changing their size.
        n = random.randint(1, 5)
        d = random.randint(n + 2, 10)
        parts = [(n, d + 1), (n, d - 1)]
        options = [f"{n}/{i}" for i in (d - 2, d, d + 2)]
        hint = "The top numbers match. Look for a bottom number between the other two."
    else:
        d = random.randint(5, 12)
        n = random.randint(2, d - 2)
        parts = [(n - 1, d), (n + 1, d)]
        options = [f"{i}/{d}" for i in (n - 2, n, n + 2)]
        hint = "The bottom numbers match. Look for a top number between the other two."
    return _item("line", parts, f"Which fraction is between {_label(parts[0])} and {_label(parts[1])}?",
                 hint, f"{n}/{d}", options)


def _left(slot):
    d = random.randint(4, 12)
    start = random.randint(3, d)
    used = random.randint(1, start - 1)
    model, story = [
        ("bottle", f"A bottle held {start}/{d} L. You poured out {used}/{d} L. How much is left?"),
        ("pie", f"You had {start}/{d} of a pie and ate {used}/{d} of the whole pie. What fraction is left?"),
        ("bar", f"A ribbon was {start}/{d} m long. You cut off {used}/{d} m. How much is left?"),
    ][slot % 3]
    return _amount(model, [(start, d), (used, d)], story,
                   "Take the used pieces away from the starting pieces. Keep the size of each piece.",
                   start - used, d, [f"Start {start}/{d}", f"Used {used}/{d}"])


def _wall(level, slot, first):
    if level == 17:
        rows = [(1, 2, (2, 6, 12)), (1, 4, (4, 8, 12)), (3, 4, (4, 8, 12)),
                (1, 2, (2, 4, 8, 12)), (1, 2, (2, 4, 6, 12))]
        n, d, sizes = rows[slot] if first else random.choice(rows)
    else:
        n, d = (2 if first and slot == 0 else random.choice((1, 2))), 3
        sizes = [3, 6, 9, 12]
        if slot:
            sizes = sorted(random.sample(sizes, 3))
    parts = [(n * size // d, size) for size in sizes]
    missing = 2 if level == 17 and first and slot == 1 else random.randrange(1, len(parts))
    labels = list(map(_label, parts))
    labels[missing] = "?"
    a, b = parts[missing]
    return _amount("wall", parts, f"Which fraction with denominator {b} equals {labels[0]}?",
                   "Follow the shaded edge down the wall. Count the shaded pieces in the missing row.",
                   a, b, labels)


def _equivalents(level, slot, first):
    if level == 19:
        n = 3 if first and slot == 0 else random.randint(1, 4)
        parts = [(n, 5), (2 * n, 10)]
        if not (first and slot == 0) and random.choice((True, False)):
            parts.reverse()
        given = _label(parts[0])
        a, b = parts[1]
        return _amount("wall", parts, f"Which fraction with denominator {b} equals {given}?",
                       "Each fifth covers two tenths. Count the shaded pieces in the second row.",
                       a, b, [given, "?"])

    # Draw the same length twice. The second bar groups the pieces as far as possible.
    options = sorted({Fraction(i, j) for j in range(2, 7) for i in range(1, j)})
    simple = random.choice(options)
    a, b = simple.numerator, simple.denominator
    group = random.randint(2, 12 // b)
    parts = [(a * group, b * group), (a, b)]
    given = _label(parts[0])
    return _item("bar", parts, f"What is {given} in simplest form?",
                 f"Group every {group} small pieces into one big piece. Count the shaded groups and all the groups.",
                 simple, options, [given, "?"])


def _add_like(level):
    d = random.randint(3, 12)
    if level == 23:
        a = random.randint(1, d - 1)
        b = random.randint(1, d - a)
    else:
        a = random.randint(2, d - 1)
        b = random.randint(d - a + 1, d - 1)
    return _amount("bar", [(a, d), (b, d)], f"What is {a}/{d} + {b}/{d}?",
                   f"Add the shaded pieces in both bars. Each whole still has {d} equal pieces.", a + b, d)


def _mixed(level, slot):
    d = random.randint(4, 12)
    rest = random.randint(1, d - 1)
    fraction, mixed = f"{d + rest}/{d}", f"1 {rest}/{d}"
    if level == 26:
        given, answer = fraction, mixed
        target = "a mixed number"
        hint = f"Set aside {d}/{d} for one whole. Count how many pieces are left over."
        options = [f"1 {i}/{d}" for i in range(1, d)]
    else:
        given, answer = mixed, fraction
        target = "one fraction"
        hint = f"One whole has {d} pieces. Add the extra pieces to that count."
        options = [f"{d + i}/{d}" for i in range(1, d)]
    return _item("line" if slot % 2 else "bar", [(d + rest, d)],
                 f"Write {given} as {target}. Keep {d} as the denominator.",
                 hint, answer, options, [given])


def _story(parts, adding, result, denominator, hint):
    a, b = map(_label, parts)
    if adding:
        model, prompt = random.choice([
            ("bar", f"You walk {a} km to a park, then {b} km to a lake. How far do you walk in all?"),
            ("bottle", f"You mix {a} L of apple juice with {b} L of water. How many litres are there in all?"),
            ("bar", f"You read for {a} of an hour, then {b} of an hour. What fraction of an hour is that in all?"),
        ])
        labels = [f"First {a}", f"Then {b}"]
        clue = "Combine the two amounts."
    else:
        model, prompt = random.choice([
            ("bar", f"Your ribbon is {a} m long. You cut off {b} m. How much is left?"),
            ("bottle", f"A jug holds {a} L of juice. You pour out {b} L. How much is left?"),
            ("bar", f"A trail is {a} km long. You walk {b} km. How far is left?"),
        ])
        labels = [f"Start {a}", f"Used {b}"]
        clue = "Take the second amount away from the first."
    return _amount(model, parts, prompt, f"{hint} {clue}", result, denominator, labels)


def _related(level, slot):
    # One large piece splits exactly into several smaller pieces.
    d = random.randint(2, 6)
    factor = random.randint(2, 12 // d)
    n = random.randint(1, d - 1)
    converted, total = n * factor, d * factor
    other_counts = [i for i in range(1, total) if i != converted]
    hint = f"Split each piece of size 1/{d} into {factor} pieces of size 1/{total}."
    if level == 21:
        m = converted if slot == 2 else random.choice(other_counts)
        parts = [(n, d), (m, total)]
        random.shuffle(parts)
        return _compare("line", parts, f"{hint} Compare the dots. The one farther right is greater.")
    if level == 22:
        parts = [(n, d)] + [(i, total) for i in random.sample(other_counts, 2)]
        random.shuffle(parts)
        return _order("bar", parts, slot, f"{hint} Compare the shaded lengths.")
    if level == 24:
        return _amount("bar", [(n, d), (converted, total)],
                       f"Which fraction with denominator {total} can you add to {n}/{d} to make one whole?",
                       f"{hint} Count the empty pieces in the second bar.", total - converted, total,
                       [f"{n}/{d}", "Gap?"])

    # Shuffle after drawing the set so both operations appear in every full story round.
    adding = level == 28 or (level == 30 and slot % 2 == 0)
    if adding:
        m = random.randint(1, total - converted)
        result = converted + m
        parts = [(n, d), (m, total)]
        random.shuffle(parts)
    else:
        m = random.choice(other_counts)
        result = abs(converted - m)
        parts = [(n, d), (m, total)]
        if m > converted:
            parts.reverse()
    if level == 30:
        return _story(parts, adding, result, total, hint)
    a, b = map(_label, parts)
    operation, action = ("+", "add") if adding else ("−", "subtract")
    return _amount("bar", parts, f"What is {a} {operation} {b}?",
                   f"{hint} Now {action} the top numbers.", result, total)


def _make(level, slot, first):
    if level <= 7:
        return _basics(level, slot)
    if level <= 15:
        return _comparisons(level, slot, first)
    if level == 16:
        return _left(slot)
    if level <= 18:
        return _wall(level, slot, first)
    if level <= 20:
        return _equivalents(level, slot, first)
    if level in (23, 25):
        return _add_like(level)
    if level in (26, 27):
        return _mixed(level, slot)
    return _related(level, slot)


def _duplicate(q, other):
    return (q["visual"] == other["visual"] or
            (q["prompt"] == other["prompt"] and q["answer"] == other["answer"]))


def questions(level, history, count):
    """Return independent sets of five, preserving a recurring miss in its own lesson."""
    if not 1 <= level <= len(LESSONS):
        raise ValueError("Unknown fractions lesson")
    events = [e for e in history if e["question"].get("kind") == "fractions"
              and e["question"].get("level") == level]
    retry = next(iter(recurring(events)), None)
    recent = [e["question"] for e in events[:3]]
    items = []
    while len(items) < count:
        batch = []
        if retry:
            q = deepcopy(retry)
            random.shuffle(q["choices"])
            batch.append(q)
            retry = None
        while len(batch) < min(5, count - len(items)):
            for attempt in range(128):
                q = _make(level, len(batch), not events and not items)
                if any(_duplicate(q, other) for other in batch):
                    continue
                if attempt < 15 and any(_duplicate(q, other) for other in recent):
                    continue
                if attempt >= 25 or sum(q["answer"] == other["answer"] for other in batch) < 2:
                    break
            else:
                raise RuntimeError("Could not draw a varied fraction lesson")
            batch.append(dict(q, kind="fractions", level=level, skill=LESSONS[level - 1]["skill"]))
        random.shuffle(batch)
        items.extend(batch)
        recent = batch[-3:]
    return items
