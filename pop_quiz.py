"""Build a personal quiz from the child's own previously completed lessons."""
from collections import Counter
import json
import random

import curriculum

SIZE = 25
PRACTICE_SIZE = 10
FINAL_PRACTICE_SIZE = 15
_EXTRA = {'fox': 'fractions', 'bear': 'reading'}


def _key(q):
    return q['kind'], curriculum._fact(q)


def _lesson_history(db, kid, cutoff):
    # Include misses on earlier tries at a level once the child has earned
    # its star. Never pull questions from abandoned rounds or unused decks.
    rows = db.execute("""
        WITH lessons AS (
            SELECT id, subject, level, json_extract(result,'$.completed') AS passed
            FROM rounds WHERE kid=? AND mode='level' AND subject IN ('math','typing',?)
                AND ended < ? AND result IS NOT NULL
        )
        SELECT r.subject, a.question, a.correct, a.mistakes
        FROM lessons r JOIN attempts a ON a.round_id=r.id
        WHERE (r.subject,r.level) IN (SELECT subject,level FROM lessons WHERE passed)
        ORDER BY a.id DESC""", (kid, _EXTRA[kid], cutoff))
    pool = {}
    tries, errors, misses = Counter(), Counter(), Counter()
    for subject, raw, correct, mistakes in rows:
        q = json.loads(raw)
        if q['kind'] != subject:
            continue
        if subject == 'reading' and (not q.get('story') or q.get('findLine')
                                     or not q.get('guided') or len(q.get('choices', [])) != 2):
            continue
        key = _key(q)
        clean = correct and not mistakes
        pool.setdefault(key, (q, clean))  # most recent attempt
        skill = q['skill']
        tries[skill] += 1
        if not clean:
            errors[skill] += 1
            misses[key] += 1
    return pool, tries, errors, misses


def _previous(db, kid, mode):
    last = db.execute("""SELECT questions FROM rounds WHERE kid=? AND mode=?
                         ORDER BY started DESC, rowid DESC LIMIT 1""", (kid, mode)).fetchone()
    return {_key(q) for q in json.loads(last[0])} if last else set()


def _shuffle(q):
    # Workbook page 4 buttons correspond to the pictures in order.
    if q.get('choices') and q.get('visual', {}).get('page') != 4:
        random.shuffle(q['choices'])
    return q


def deck(db, kid, cutoff):
    """Use starred lessons up to the current attempt. A retry favors different facts."""
    pool, tries, errors, misses = _lesson_history(db, kid, cutoff)
    if len({_prompt(q) for q, _ in pool.values()}) < SIZE:
        return []

    previous = _previous(db, kid, 'pop')
    skills, prompts = set(), set()

    def pick(subject, practice=False):
        def score(key):
            q, clean = pool[key]
            skill = q['skill']
            difficulty = errors[skill] / tries[skill]
            # Subject and past results come first. Break ties in favor of
            # fresh material, distinct skills, then actual skill accuracy.
            return (q['kind'] == subject,
                    misses[key] > 0 if practice else clean,
                    key not in previous, skill not in skills,
                    difficulty if practice else -difficulty,
                    misses[key] if practice else -misses[key], random.random())

        key = max((k for k, (q, _) in pool.items() if _prompt(q) not in prompts), key=score)
        q, _ = pool.pop(key)
        skills.add(q['skill'])
        prompts.add(_prompt(q))
        return _shuffle(q)

    return _arrange(kid, pick)


def _arrange(kid, pick, challenge=False):
    # Five groups of five. Separate challenging questions with familiar
    # work and give each subject a consistent share across attempts.
    extra = _EXTRA[kid]
    typing = [pick('typing') for _ in range(5)]
    review = ['math'] * 10 if kid == 'bear' else ['math'] * 3 + ['fractions'] * 7
    practice = [pick(subject, True) for subject in review]
    extra_count = 2 if kid == 'bear' else 3
    familiar = [pick(extra) for _ in range(extra_count)]
    # Challenge mode adds two more challenging math slots to the usual ten.
    math = [pick('math', challenge and i in (1, 5)) for i in range(10 - extra_count)]
    random.shuffle(practice)
    result = []
    for i in range(5):
        special = i in ((1, 3) if kid == 'bear' else (0, 2, 4))
        result.extend((math.pop(), practice.pop(), typing[i], practice.pop(),
                       familiar.pop() if special else math.pop()))
    return result


def _prompt(q):
    # Don't present a reversed sum or product as a new question.
    text = q['prompt'].strip().casefold()
    parts = text.split()
    if q['kind'] == 'math' and len(parts) == 3 and parts[1] in ('+', '×'):
        text = (' ' + parts[1] + ' ').join(sorted((parts[0], parts[2])))
    elif q.get('visual') or text.startswith('which number'):
        # Each diagram or set of choices can give the same words a new answer.
        return _key(q)
    return q['kind'], text


def available(db, kid, cutoff):
    """Count distinct questions toward unlocking the quiz on a new profile."""
    pool, *_ = _lesson_history(db, kid, cutoff)
    return min(SIZE, len({_prompt(q) for q, _ in pool.values()}))


def challenge_deck(db, kid, cutoff):
    """Deal a fresh 25, prioritizing unused examples from starred lessons."""
    pool, tries, errors, misses = _lesson_history(db, kid, cutoff)
    recent = {}
    age = 0
    for raw, submitted in db.execute("""
            SELECT questions, result IS NOT NULL FROM rounds WHERE kid=? AND mode='pop'
            ORDER BY started DESC, rowid DESC""", (kid,)):
        # A quit before question one cannot hide the last submitted quiz.
        if not submitted and recent:
            continue
        for q in json.loads(raw):
            recent.setdefault(_key(q), age)
            recent.setdefault(_prompt(q), age)
        age += submitted

    candidates = {}
    for key, (q, clean) in pool.items():
        prompt = _prompt(q)
        distance = min(recent.get(key, age + 1), recent.get(prompt, age + 1))
        candidates[key] = q, clean, prompt, distance
    if len({prompt for _, _, prompt, _ in candidates.values()}) < SIZE:
        return []

    picked, skills = set(), set()

    def pick(subject, practice=False):
        def score(key):
            q, clean, _, distance = candidates[key]
            skill = q['skill']
            difficulty = errors[skill] / tries[skill]
            # Use the last deck only to fill gaps when fewer than 25
            # other prompts are available. A small library can still retry.
            return (distance > 0, q['kind'] == subject, distance > age, distance // 3,
                    bool(misses[key]) if practice else clean, skill not in skills,
                    difficulty if practice else -difficulty,
                    q.get('level', 0) if practice else 0, random.random())

        key = max((k for k, (_, _, prompt, _) in candidates.items() if prompt not in picked),
                  key=score)
        q, _, prompt, _ = candidates[key]
        picked.add(prompt)
        skills.add(q['skill'])
        return _shuffle(q)

    return _arrange(kid, pick, challenge=True)


def practice_deck(db, kid, cutoff, count=PRACTICE_SIZE, *, history_cutoff=None):
    """A short, hint-friendly lesson review, adapted to the last failed quiz."""
    if count not in (PRACTICE_SIZE, FINAL_PRACTICE_SIZE):
        raise ValueError("Unknown quiz practice length")
    pool, tries, errors, misses = _lesson_history(db, kid, cutoff if history_cutoff is None else history_cutoff)
    if len(pool) < count:
        return []

    # Only a submitted quiz sets targets. Abandoned and in-progress rounds
    # cannot replace a previous attempt's review list.
    attempts = db.execute("""
        SELECT question, correct, mistakes FROM attempts WHERE round_id = (
            SELECT id FROM rounds WHERE kid=? AND mode='pop' AND ended>=?
                AND json_extract(result,'$.total')=? AND NOT json_extract(result,'$.completed')
            ORDER BY ended DESC, rowid DESC LIMIT 1
        )""", (kid, cutoff, SIZE))
    targets = Counter()
    wrong, corrected, tested = set(), set(), set()
    for raw, correct, mistakes in attempts:
        question = json.loads(raw)
        key = _key(question)
        if key not in pool:
            continue
        tested.add(key)
        if not correct:
            wrong.add(key)
            targets[key[0], question['skill']] += 1
        elif mistakes:
            corrected.add(key)

    last = _previous(db, kid, 'prep')
    seen, prompts = set(), set()

    def pick(subject, *, reserve=False, warm=False):
        def score(key):
            q, clean = pool[key]
            kind, skill = q['kind'], q['skill']
            topic = kind, skill
            same = kind == subject
            difficulty = errors[skill] / tries[skill]
            targeted = targets[topic] > 0
            if warm:
                return same, clean and key not in wrong, not targeted, key not in last, -difficulty, random.random()
            # First try a different example of a missed skill. For repeats
            # or tricky keystrokes, revisit the exact item with hints.
            revisit = kind == 'typing' or topic in seen
            return (not reserve or same, targeted, same, not targeted and key in corrected,
                    topic not in seen, key not in last,
                    targeted and (key in wrong if revisit else key not in tested),
                    key in wrong, q['prompt'] not in prompts, misses[key] > 0, difficulty, random.random())

        key = max(pool, key=score)
        q, _ = pool.pop(key)
        topic = q['kind'], q['skill']
        prompts.add(q['prompt'])
        if not warm:
            seen.add(topic)
            targets[topic] -= 1
        return _shuffle(q)

    # Reserve one of each subject, then allow the other slots to follow
    # missed topics, even if a child struggled mostly in one subject.
    warmup = pick('math', warm=True)
    extra = pick(_EXTRA[kid], reserve=True)
    typing = pick('typing', reserve=True)
    other = 'fractions' if kid == 'fox' else 'math'
    questions = [warmup, pick(other), pick('typing'), pick('math'), extra,
                 pick('math'), pick(other), typing, pick(other), pick('math')]
    if count == FINAL_PRACTICE_SIZE:
        # Continue with the same pool so remaining missed skills come first
        # and the five extra questions can't repeat the first ten facts.
        questions.extend(pick(subject) for subject in (other, 'math', 'typing', other, 'math'))
    return questions
