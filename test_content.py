"""Pack authoring, slot isolation and credit persistence. Always use fresh state."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

import content
import server


class PackTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.packs, self.state = root / 'packs', root / 'state'
        self.path = content.new_pack(self.packs, 'acorn-math', 'all')
        self.pack = content.load(self.packs)['acorn-math']
        self.restart()

    def restart(self):
        self.site = server.Site(self.state, packs_dir=self.packs)

    def get(self, route, kid='bear'):
        return self.site.request('GET', '/api/' + route, {'kid': kid})[0]

    def answer(self, **changes):
        body = dict(kid='bear', pack='acorn-math', lesson='count-together', card='acorns', answer='3')
        body.update(changes)
        return self.site.request('POST', '/api/packs/answer', body)[0]

    def test_samples_and_visibility(self):
        samples = content.load()
        for slot, track in content.TRACKS.items():
            self.assertEqual(samples[track]['track'], track)
            self.assertIn(samples[track], content.available(samples, slot))
            content.new_pack(self.packs, track, track)
        self.restart()
        for kid, track in content.TRACKS.items():
            packs = self.get('packs', kid)
            self.assertEqual({p['id'] for p in packs}, {'acorn-math', track})
            card = packs[0]['lessons'][0]['cards'][0]
            self.assertEqual(set(card), {'id', 'prompt', 'choices', 'done'})
            self.assertFalse(card['done'])
        with self.assertRaises(server.Problem):
            self.answer(pack='grade-3')
        self.assertEqual(self.get('profile')['points'], 0)

    def test_invalid_cards_and_unknown_fields(self):
        for changes in [
            {'id': '../foo'}, {'id': 'bad--slug'}, {'answer': 'three'}, {'answer': 3},
            {'choices': ['3', '3']}, {'choices': ['3']}, {'choices': list('12345')},
            {'prompt': 'x' * 181}, {'explain': 'two\nlines'}, {'script': 'unused'}
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                pack = deepcopy(self.pack)
                pack['lessons'][0]['cards'][0].update(changes)
                content.validate(pack)
        for changes in [{'track': 'unknown'}, {'lessons': []}, {'lessons': self.pack['lessons'] * 2}]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                content.validate(dict(self.pack, **changes))

    def test_invalid_files_fail_with_path_and_never_overwrite(self):
        with self.assertRaises(FileExistsError):
            content.new_pack(self.packs, self.pack['id'], 'all')
        self.assertEqual(content.load(self.packs)[self.pack['id']], self.pack)
        for text in ['{"id":"x","id":"x"}', '[]', '{', ' ' * 1_000_001,
                     json.dumps(dict(self.pack, id='another-name'))]:
            self.path.write_text(text, encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'pack.json'):
                self.restart()
        self.path.unlink()
        self.restart()
        self.assertEqual(self.get('packs'), [])

    def test_no_rewards_for_mistakes_or_forged_requests(self):
        result = self.answer(answer='2')
        self.assertFalse(result['correct'])
        self.assertTrue(result['explain'])
        self.assertEqual(result['points'], 0)
        for changes in [{'kid': 'new'}, {'answer': '5'}, {'card': 'missing'},
                        {'lesson': 'missing'}, {'pack': 'unknown'}, {'points': 50}]:
            with self.subTest(changes=changes), self.assertRaises(server.Problem):
                self.answer(**changes)
        self.assertEqual(self.get('profile')['points'], 0)
        self.assertFalse(self.get('packs')[0]['lessons'][0]['cards'][0]['done'])

    def test_two_devices_one_credit_per_learner_and_report(self):
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(lambda _: self.answer(), range(2)))
        self.assertEqual(sorted(r['points'] for r in results), [0, 2])
        self.assertTrue(all(r['correct'] for r in results))
        self.assertEqual(self.get('profile', 'fox')['points'], 0)
        self.assertEqual(self.answer(kid='fox')['points'], 2)
        self.restart()
        self.assertEqual(self.answer()['points'], 0)
        report, _ = self.site.request('POST', '/api/parent/login',
                                      {'pin': self.site.parents.path.read_text().strip()})
        for child in report['kids']:
            self.assertEqual(child['weeklyCredits']['pack'], 2)
            self.assertEqual(child['points'], 2)
            self.assertEqual(child['rounds'], 0)

    def test_edit_reorder_and_resume_with_active_round(self):
        self.site.request('POST', '/api/start', dict(kid='bear', mode='level', subject='math'))
        active = self.get('profile')['active']
        self.answer()
        cards = self.pack['lessons'][0]['cards']
        cards[0]['prompt'] = 'How many is two plus one?'
        cards.insert(0, dict(cards[0], id='new-card', prompt='What comes after two?'))
        self.path.write_text(json.dumps(self.pack), encoding='utf-8')
        self.restart()
        loaded = self.get('packs')[0]['lessons'][0]['cards']
        self.assertEqual([c['done'] for c in loaded], [False, True])
        self.assertEqual(self.answer()['points'], 0)
        self.assertEqual(self.answer(card='new-card')['points'], 2)
        self.assertEqual(self.get('profile')['active'], active)

    def test_nicknames_change_only_labels(self):
        self.answer()
        path = self.state / 'players.json'
        names = {'bear': 'Pip', 'fox': 'Scout'}
        path.write_text(json.dumps(names))
        self.restart()
        self.assertEqual(self.get('players')['names'], names)
        self.assertEqual(self.get('profile')['points'], 2)
        for bad in [{'bear': 'Solo'}, dict(names, fox='pip'), dict(names, bear='<html>')]:
            path.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):
                self.restart()
