"""Winter medals from saved practice. Each milestone keeps its first unlock time."""
from collections import defaultdict
from datetime import date


def collection(kid, finished, finishing_at=None, today=None, chests=(), *, quiz_enabled=True):
    """Read one child's completed rounds, including replays, in time order."""
    extra = 'fractions' if kid == 'fox' else 'reading'
    days, tables, math_levels, stories = {}, {}, {}, {}
    strong, perfect = defaultdict(dict), defaultdict(dict)
    passed, starred = [], {}
    for r in sorted(finished, key=lambda row: row['at']):
        at, mode, subject = r['at'], r['mode'], r['subject']
        day = date.fromtimestamp(at)
        if mode == 'pop' and r['completed']:
            passed.append(at)
        if mode in ('pop', 'prep', 'checkpoint') or r['total'] < 5:
            continue
        if subject not in ('math', 'typing', 'chess', extra):
            continue
        if subject == 'chess' and mode not in ('level', 'review'):
            continue
        if mode == 'level' and r['completed']:
            starred.setdefault((subject, r['level']), at)
        days.setdefault(day, at)
        # Typing accuracy counts corrections, even when every word was finished.
        if r['accuracy'] < 80:
            continue
        strong[subject].setdefault(day, at)
        if subject in ('math', 'fractions'):
            strong['numbers'].setdefault(day, at)
        if r['accuracy'] != 100:
            continue
        perfect[subject].setdefault(day, at)
        level = r['level']
        if subject == 'math' and mode == 'flash' and 1 <= level <= 12 and r['correct'] == 10:
            tables.setdefault(level, at)
        if subject == 'math' and mode == 'level' and level >= 35:
            math_levels.setdefault(level, at)
        if subject == 'reading' and mode == 'level' and r['correct'] == 5:
            stories.setdefault(level, at)

    def together(*subjects):
        # The last qualifying subject completes the set for that local day.
        for day in days:
            if all(day in strong[s] for s in subjects):
                yield max(strong[s][day] for s in subjects)

    badges = []

    def badge(title, goal, milestones, target=1):
        times = sorted(milestones)
        badges.append(dict(id=len(badges), title=title, goal=goal, target=target,
                           current=min(len(times), target),
                           earnedAt=times[target - 1] if len(times) >= target else None))

    # Bronze
    badge('First Snow', 'Finish a practice round of 5 or more questions.', days.values())
    badge('Bullseye', 'Score 100% in a math round.', perfect['math'].values())
    badge('Quick Keys', 'Type a whole round with 100% accuracy.', perfect['typing'].values())
    if quiz_enabled or passed:
        badge('Game On', 'Pass a game time quiz.', passed)
    else:
        # Keep every medal and the crown attainable when quizzes are off.
        badge('Star Collector', 'Earn a star in 5 different lessons.', starred.values(), 5)
    review = [finishing_at] if finishing_at is not None else []
    badge('Knight School', 'Solve all 4 chess finishing puzzles.', review)

    # Silver
    badge('Snow Week', 'Practice on 7 different days.', days.values(), 7)
    numbers = 'math or fractions' if kid == 'fox' else 'math'
    badge('Power Pair', f'On 7 days, score 80% or more in typing and in {numbers}.',
          together('numbers', 'typing'), 7)
    badge('Fraction Wizard' if kid == 'fox' else 'Bookworm',
          f'Score 100% in {extra} on 6 different days.', perfect[extra].values(), 6)
    badge('Castle Climber', 'Score 80% or more in chess lessons or reviews on 5 different days.',
          strong['chess'].values(), 5)
    badge('Four Stars', 'On 3 days, score 80% or more in all 4 subjects.',
          together('math', 'typing', extra, 'chess'), 3)

    # Gold
    if kid == 'fox':
        badge('Table Titan', 'Get 10/10 on each times table quiz from ×1 to ×12.', tables.values(), 12)
        badge('Crystal Clear', 'Score 100% in fractions on 12 different days.', perfect[extra].values(), 12)
    else:
        badge('Number Ninja', 'Score 100% on 25 different math lessons at level 35 or higher.',
              math_levels.values(), 25)
        badge('Story Detective', 'Get 5/5 on 10 different reading lessons.', stories.values(), 10)
    badge('Ice Shield', 'Type a round with 100% accuracy on 14 different days.', perfect['typing'].values(), 14)
    badge('Chess Star', 'Score 100% in chess lessons or reviews on 8 different days.',
          perfect['chess'].values(), 8)
    # Keep the crown at 14 so saved round receipts retain their original IDs.
    badge('Winter Crown', 'Collect all 17 other medals.', (), 17)
    opened = [c['opened'] for c in chests]
    badge('Trailhead', 'Open your first daily quest chest.', opened)
    badge('Treasure Hunter', 'Open 5 daily quest chests.', opened, 5)
    badge('Light the Village', 'Open 10 daily quest chests.', opened, 10)
    earned = [b['earnedAt'] for b in badges if b['earnedAt'] is not None]
    badges[14].update(current=len(earned), earnedAt=max(earned) if len(earned) == 17 else None)
    # Let the child choose a table or lesson that still counts, and show when
    # a day is already counted so another replay won't look like lost credit.
    badges[10]['cleared'] = sorted(tables if kid == 'fox' else math_levels)
    if kid == 'bear':
        badges[11]['cleared'] = sorted(stories)
    if today is not None:
        for i, dates in [(5, days), (7, perfect[extra]), (8, strong['chess']),
                         (12, perfect['typing']), (13, perfect['chess'])]:
            badges[i]['today'] = today in dates
        if kid == 'fox':
            badges[11]['today'] = today in perfect[extra]
        for i, subjects in [(6, ['numbers', 'typing']), (9, ['math', 'typing', extra, 'chess'])]:
            badges[i]['remaining'] = ['math' if s == 'numbers' else s for s in subjects
                                      if today not in strong[s]]
            badges[i]['today'] = not badges[i]['remaining']
    return badges
