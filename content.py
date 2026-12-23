"""Validate data-only lesson packs and create starter packs. Standard library only."""

import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent / 'packs'
TRACKS = {'bear': 'kindergarten', 'fox': 'grade-3'}
NAMES = {'bear': 'Bear', 'fox': 'Fox'}
AUDIENCES = (*TRACKS.values(), 'all')


def _unique(fields):
    result = {}
    for key, value in fields:
        if key in result:
            raise ValueError(f'Duplicate JSON key {key!r}')
        result[key] = value
    return result


def _read(path):
    if path.stat().st_size > 1_000_000:
        raise ValueError('File exceeds 1 MB')
    try:
        return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=_unique)
    except RecursionError:
        raise ValueError('JSON nesting is too deep') from None


def players(directory):
    """Nicknames are optional local settings. Slot IDs and progress stay fixed."""
    path = directory / 'players.json'
    if not path.exists():
        return NAMES.copy()
    labels = _read(path)
    _keys(labels, set(NAMES), 'players.json')
    for value in labels.values():
        if (not isinstance(value, str) or value != value.strip()
                or not re.fullmatch(r'[^\W_][\w -]{0,13}', value)):
            raise ValueError('Use a nickname of 1 to 14 letters, digits, spaces, hyphens or underscores.')
    if len({v.casefold() for v in labels.values()}) != len(labels):
        raise ValueError('Choose different nicknames for each player.')
    return labels


def _keys(record, expected, where):
    if not isinstance(record, dict):
        raise ValueError(f'{where} must be an object')
    if set(record) != expected:
        missing = ', '.join(sorted(expected - record.keys()))
        extra = ', '.join(sorted(record.keys() - expected))
        raise ValueError(f'{where} has missing fields ({missing}) or unexpected fields ({extra})')


def _text(value, limit, where):
    if not (isinstance(value, str) and 1 <= len(value) <= limit
            and value.strip() == value and value.isprintable()):
        raise ValueError(f'{where} must be a single line of 1 to {limit} characters without outer spaces')


def _identifier(value, where):
    _text(value, 40, where)
    if not re.fullmatch('[a-z][a-z0-9]*(-[a-z0-9]+)*', value):
        raise ValueError(f'{where} needs a lowercase ID such as forest-counting')


def _rows(items, fields, where):
    if not isinstance(items, list) or not 1 <= len(items) <= 50:
        raise ValueError(f'{where} needs 1 to 50 entries')
    seen = set()
    for index, item in enumerate(items):
        position = f'{where}[{index}]'
        _keys(item, fields, position)
        _identifier(item['id'], position + '.id')
        if item['id'] in seen:
            raise ValueError(f'{position} repeats an ID')
        seen.add(item['id'])
        yield item, position


def validate(pack):
    _keys(pack, {'id', 'track', 'title', 'lessons'}, 'pack')
    _identifier(pack['id'], 'id')
    if pack['track'] not in AUDIENCES:
        raise ValueError('track must be one of ' + ', '.join(AUDIENCES))
    _text(pack['title'], 50, 'title')
    for lesson, where in _rows(pack['lessons'], {'id', 'title', 'intro', 'cards'}, 'lessons'):
        _text(lesson['title'], 50, where + '.title')
        _text(lesson['intro'], 240, where + '.intro')
        for card, loc in _rows(lesson['cards'], {'id', 'prompt', 'choices', 'answer', 'explain'}, where + '.cards'):
            _text(card['prompt'], 180, loc + '.prompt')
            _text(card['explain'], 180, loc + '.explain')
            choices = card['choices']
            if not isinstance(choices, list) or not 2 <= len(choices) <= 4:
                raise ValueError(f'{loc} needs 2 to 4 choices')
            for option in choices:
                _text(option, 60, loc + '.choices')
            if len(set(choices)) != len(choices) or card['answer'] not in choices:
                raise ValueError(f'{loc} needs distinct choices and an answer matching one choice exactly')


def load(directory=ROOT):
    """Load once at startup. No pack code, templates or imported modules."""
    if not directory.is_dir():
        raise ValueError(f'Pack directory missing: {directory}')
    result = {}
    for path in sorted(directory.glob('*/pack.json')):
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError(f'Use regular files and folders for packs: {path}')
        try:
            pack = _read(path)
            validate(pack)
            if pack['id'] != path.parent.name:
                raise ValueError('id must match the folder name')
            result[pack['id']] = pack
        except ValueError as exc:
            raise ValueError(f'{path}: {exc}') from None
    return result


def available(packs, kid):
    return [p for p in packs.values() if p['track'] in ('all', TRACKS[kid])]


def key(pack, lesson, card):
    return '/'.join((pack['id'], lesson['id'], card['id']))


def library(packs, kid, solved):
    """Send only learner-facing fields. Keep answers and explanations on the server."""
    result = []
    for pack in available(packs, kid):
        lessons = []
        for lesson in pack['lessons']:
            cards = [dict(id=c['id'], prompt=c['prompt'], choices=c['choices'],
                          done=key(pack, lesson, c) in solved) for c in lesson['cards']]
            lessons.append(dict(id=lesson['id'], title=lesson['title'], intro=lesson['intro'], cards=cards))
        result.append(dict(id=pack['id'], title=pack['title'], lessons=lessons))
    return result


def new_pack(directory, name, track):
    _identifier(name, 'folder name')
    pack = dict(id=name, track=track, title=name.replace('-', ' ').title(), lessons=[
        dict(id='count-together', title='Count together', intro='Start at two and count one more.', cards=[
            dict(id='acorns', prompt='Two acorns fall. One more lands. How many now?',
                 choices=['2', '3', '4'], answer='3', explain='One step after two is three.')
        ])
    ])
    validate(pack)
    folder = directory / name
    folder.mkdir(parents=True, exist_ok=False)
    (folder / 'pack.json').write_text(json.dumps(pack, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    return folder / 'pack.json'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packs', type=Path, default=ROOT, help='Parent directory of the packs')
    commands = parser.add_subparsers(required=True, dest='command')
    commands.add_parser('check', help='Validate every pack')
    new = commands.add_parser('new', help='Create a starter pack in a new folder')
    new.add_argument('id')
    new.add_argument('--track', choices=AUDIENCES, required=True)
    args = parser.parse_args()
    try:
        if args.command == 'new':
            print(new_pack(args.packs, args.id, args.track))
        else:
            packs = load(args.packs)
            if not packs:
                raise ValueError('No packs found. Expected a subfolder containing pack.json.')
            for pack in packs.values():
                size = sum(len(lesson['cards']) for lesson in pack['lessons'])
                print(f"OK  {pack['id']}  {pack['track']}  {len(pack['lessons'])} lessons  {size} cards")
    except (ValueError, OSError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
