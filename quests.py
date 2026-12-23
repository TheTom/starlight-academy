"""Daily adventures on the server's calendar. Saved rounds are the source of truth."""

from collections import defaultdict
from datetime import date, datetime, timedelta

CHEST_POINTS = 25
SCHEMA = """
CREATE TABLE IF NOT EXISTS quest_chests (
    kid TEXT NOT NULL, day TEXT NOT NULL, opened INTEGER NOT NULL,
    equipped INTEGER NOT NULL DEFAULT 0, PRIMARY KEY(kid,day)
);
CREATE TABLE IF NOT EXISTS quest_moves (
    kid TEXT NOT NULL, day TEXT NOT NULL, PRIMARY KEY(kid,day)
);
"""

# Each chapter can be played in any order. The rotating goals are independent
# of a child's unlocked level, so leveling up never moves today's finish line.
CHAPTERS = (
    (
        'The lost sled',
        'My sled is lost in the snow! Light three lamps to guide it home.',
        'My sled followed your lights all the way home. Hop on for a ride!',
        ('Count the bells', 'Read the map', 'Send a signal'),
    ),
    (
        'The ice bridge',
        'The bridge broke! Help me get the little bears across.',
        'The bears made it across! The smallest one just waved at you.',
        ('Find a path', 'Lead the bears', 'Fix the bridge'),
    ),
    (
        'The cocoa cart',
        'Our neighbors are cold. Let’s bring them hot cocoa!',
        'Everyone has a warm mug. I saved the last marshmallow for you!',
        ('Write the menu', 'Count the cups', 'Fill the mugs'),
    ),
    (
        'Snow fort rescue',
        'Snow has buried the fort. Three friends need our help!',
        'All three friends are safe. They named the fort after you!',
        ('Open the gate', 'Call the team', 'Dig a tunnel'),
    ),
    (
        'The midnight train',
        'We have mail for the mountain. Let’s get the train moving!',
        'The train is on its way. Can you hear the whistle?',
        ('Print the tickets', 'Clear the tracks', 'Load the mail'),
    ),
    (
        'The star parade',
        'The parade starts soon. Help me finish the floats!',
        'Your star is shining over the parade. Come lead the band!',
        ('Count the lights', 'Invite the band', 'Make a star'),
    ),
    (
        'The frozen bell',
        'Ice covers the village bell. Let’s make it ring again!',
        'Ding, dong! Even the owls are singing along.',
        ('Find the bell', 'Melt the ice', 'Ring the bell'),
    ),
)
# (activity, required accuracy). First Moves has its own two-solo-move check.
ROUTES = {
    'fox': (
        (('math', 80), ('fractions', 80), ('typing', 80)),
        (('fractions', 80), ('chess', 80), ('math', 100)),
        (('typing', 90), ('flash', 80), ('fractions', 100)),
        (('chess', 80), ('typing', 90), ('fractions', 80)),
        (('typing', 95), ('chess', 80), ('math', 80)),
        (('math', 100), ('typing', 90), ('fractions', 80)),
        (('fractions', 80), ('flash', 90), ('chess', 100)),
    ),
    'bear': (
        (('math', 80), ('reading', 60), ('typing', 80)),
        (('reading', 60), ('moves', 1), ('math', 80)),
        (('typing', 85), ('math', 80), ('reading', 60)),
        (('moves', 1), ('typing', 80), ('reading', 60)),
        (('typing', 85), ('moves', 1), ('math', 80)),
        (('math', 80), ('typing', 80), ('reading', 60)),
        (('reading', 60), ('math', 80), ('moves', 1)),
    ),
}
TITLES = (
    'Trail Scout',
    'Snow Rider',
    'Cocoa Captain',
    'Frost Ranger',
    'Star Keeper',
    'Sled Pilot',
    'Moon Walker',
    'Ice Knight',
    'Wolf Whisperer',
    'Lantern Legend',
    'Snow Mage',
    'Frost Phoenix',
    'Mountain Hero',
    'Aurora Keeper',
    'Winter Royalty',
    'North Wind',
    'Comet Rider',
    'Icebound Hero',
    'Sky Guardian',
    'Polar Champion',
    'North Star',
)


def chapter(day):
    return day.weekday()


def description(kid, kind, target):
    if kind == 'moves':
        return 'Make 2 solo moves in First Moves.'
    if kind == 'reading':
        return 'Get 3 of 5 right in a story.'
    if kind == 'flash':
        return f'Get {target // 10} of 10 right on a times table quiz.'
    if kind == 'typing':
        return f'Type with {target}% accuracy or better.'
    if kid == 'bear' and kind == 'math':
        return 'Get 4 of 5 right in math.'
    return f'Score {target}% or better in {kind}.' if target < 100 else f'Get 100% in {kind}.'


def scores(finished, move_days, today):
    best = defaultdict(dict)
    for r in finished:
        day = date.fromtimestamp(r['at'])
        if day > today or r['total'] < 5 or r['mode'] in ('checkpoint', 'pop', 'prep'):
            continue
        subject, mode = r['subject'], r['mode']
        if subject in ('reading', 'chess') and mode not in ('level', 'review'):
            continue
        marks = best[day]
        marks[subject] = max(marks.get(subject, 0), r['accuracy'])
        if subject == 'math' and mode == 'flash' and r['total'] == 10:
            marks['flash'] = max(marks.get('flash', 0), r['accuracy'])
    for day in move_days:
        if day <= today:
            best[day]['moves'] = 1
    return best


def board(kid, today, finished, move_days, chests):
    best = scores(finished, move_days, today)
    slot = chapter(today)
    heading, story, ending, names = CHAPTERS[slot]
    tasks = []
    for name, (kind, target) in zip(names, ROUTES[kid][slot]):
        current = best[today].get(kind, 0)
        subject = {'moves': 'chess', 'flash': 'math'}.get(kind, kind)
        tasks.append(
            dict(
                subject=subject,
                kind=kind,
                name=name,
                goal=description(kid, kind, target),
                current=current,
                target=target,
                done=current >= target,
            )
        )
    opened = {c['day'] for c in chests}
    ready = sorted(
        d.isoformat()
        for d, marks in best.items()
        if d.isoformat() not in opened
        and all(marks.get(k, 0) >= target for k, target in ROUTES[kid][chapter(d)])
    )
    titles = [
        dict(day=c['day'], name=TITLES[i] if i < len(TITLES) else f'North Star {i + 1}')
        for i, c in enumerate(chests)
    ]
    title = next((t['name'] for t, c in zip(titles, chests) if c['equipped']), '')
    return dict(
        date=today.isoformat(),
        heading=heading,
        story=story,
        ending=ending,
        tasks=tasks,
        resetsAt=int(datetime.combine(today + timedelta(days=1), datetime.min.time()).timestamp()),
        completed=sum(t['done'] for t in tasks),
        opened=len(opened),
        chestPoints=CHEST_POINTS,
        ready=ready[0] if ready else None,
        waiting=len(ready),
        titles=titles,
        title=title,
    )
