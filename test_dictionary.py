"""Fox's untimed dictionary practice on a temporary Starlight site."""
from concurrent.futures import ThreadPoolExecutor
import unittest
from uuid import uuid4

import server
import test_server


class DictionaryTests(unittest.TestCase):
    def setUp(self):
        self.t = test_server.PracticeTests()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)

    def complete(self, lesson, step, independent):
        return self.t.post('dictionary', kid='fox', lesson=lesson, step=step,
                           independent=independent)['dictionary']

    def test_resume_any_lesson_keep_first_results_and_show_parents(self):
        progress = [dict(done=0, independent=0) for _ in range(9)]
        self.assertEqual(self.t.profile()['dictionary'], progress)
        self.assertIsNone(self.t.profile('bear').get('dictionary'))
        for lesson in (4, 1, 0, 2, 3, 6, 5, 8, 7):
            for step in range(3):
                independent = step != 1
                progress[lesson]['done'] += 1
                progress[lesson]['independent'] += int(independent)
                self.assertEqual(self.complete(lesson, step, independent), progress)
                self.t.site = server.Site(self.t.site.path.parent)
                self.assertEqual(self.t.profile()['dictionary'], progress)
            for step in range(3):
                self.assertEqual(self.complete(lesson, step, step == 1), progress)
        kids = self.t.post('parent/login', pin=self.t.pin)['kids']
        reports = {k['kid']: k.get('dictionary') for k in kids}
        self.assertEqual(reports, dict(fox=progress, bear=None))
        self.assertEqual({k['kid']: k['earned'] for k in kids}, {'fox': 54, 'bear': 0})

    def test_first_card_and_replay_tickets_each_pay_once(self):
        t = self.t
        first = dict(kid='fox', lesson=8, step=0, independent=False,
                     ticket=uuid4().hex, replay=False)
        a = t.post('dictionary', **first)
        self.assertEqual((a['points'], a['balance'], a['earned']), (2, 2, 2))
        self.assertEqual(t.post('dictionary', **first), a)
        other_device = t.post('dictionary', **dict(first, ticket=uuid4().hex))
        self.assertEqual(other_device['points'], 0)
        self.assertEqual(other_device['walletVersion'], a['walletVersion'])
        for step in (1, 2):
            done = t.post('dictionary', **dict(first, step=step, ticket=uuid4().hex))
        self.assertEqual(done['balance'], 6)

        replay = dict(first, ticket=uuid4().hex, replay=True, independent=True)
        with ThreadPoolExecutor(max_workers=2) as pool:
            left, right = pool.map(lambda _: t.post('dictionary', **replay), range(2))
        self.assertEqual(left, right)
        self.assertEqual((left['points'], left['balance'], left['earned']), (1, 7, 7))
        self.assertGreater(left['walletVersion'], done['walletVersion'])
        self.assertEqual(left['dictionary'], done['dictionary'])
        t.site = server.Site(t.site.path.parent)
        self.assertEqual(t.post('dictionary', **replay), left)
        self.assertEqual(t.post('dictionary', **first)['points'], 2)
        self.assertEqual(t.profile()['points'], 7)
        report = t.post('parent/login', pin=t.pin)['kids'][0]
        self.assertEqual((report['daily'][-1]['points'], report['rounds']), (7, 0))
        self.assertEqual(report['walletVersion'], left['walletVersion'])
        self.assertEqual(report['dictionary'][8], dict(done=3, independent=0))

    def test_replay_needs_ticket_and_finished_lesson(self):
        t = self.t
        data = dict(kid='fox', lesson=0, step=0, independent=True)
        ticket = uuid4().hex
        t.post('dictionary', **data, ticket=ticket, replay=False)
        before = t.profile()
        for extra in (dict(ticket=uuid4().hex), dict(replay=True),
                      dict(ticket='invalid', replay=False), dict(ticket=uuid4().hex, replay=1),
                      dict(ticket=uuid4().hex, replay=True), dict(ticket=ticket, replay=False, step=1)):
            with self.subTest(extra=extra), self.assertRaises(server.Problem):
                t.post('dictionary', **dict(data, **extra))
        self.assertEqual(t.profile(), before)

    def test_tickets_cannot_cross_between_dictionary_and_coach(self):
        t = self.t
        card = dict(kid='fox', lesson=2, step=0, independent=True, replay=False)
        lesson = dict(kid='bear', area='stories', lesson='who', clean=True)
        first, second = uuid4().hex, uuid4().hex
        t.post('coach', **lesson, ticket=first)
        with self.assertRaises(server.Problem):
            t.post('dictionary', **card, ticket=first)
        self.assertEqual(t.post('dictionary', **card, ticket=second)['points'], 2)
        with self.assertRaises(server.Problem):
            t.post('coach', kid='bear', area='fingers', lesson='bumps', clean=True, ticket=second)
        self.assertEqual(t.profile('bear')['points'], 0)
        self.assertEqual(t.profile()['points'], 2)

    def test_invalid_and_skipped_cards_never_advance(self):
        initial = self.complete(1, 0, False)
        data = dict(kid='fox', lesson=1, step=1, independent=True)
        for key, values in (('kid', ('bear', None, [])), ('lesson', (-1, 9, True, 1.0, '1')),
                            ('step', (-1, 3, True, 1.0, '1')), ('independent', (0, 1, 'yes', None))):
            with self.assertRaises(server.Problem):
                self.t.post('dictionary', **{k: v for k, v in data.items() if k != key})
            for value in values:
                with self.subTest(key=key, value=value), self.assertRaises(server.Problem):
                    self.t.post('dictionary', **{**data, key: value})
        with self.assertRaises(server.Problem):
            self.t.post('dictionary', **data, points=10)
        for lesson in (0, 1):
            with self.assertRaises(server.Problem) as error:
                self.complete(lesson, 2, True)
            self.assertEqual(error.exception.status, 409)
        self.assertEqual(self.t.profile()['dictionary'], initial)

    def test_legacy_simultaneous_writes_pay_once_and_leave_active_round_untouched(self):
        self.t.play(self.t.start())
        self.t.answer(self.t.start(mode='timed'))
        before = self.t.profile()
        bear = self.t.profile('bear')
        with ThreadPoolExecutor(max_workers=2) as pool:
            a, b = pool.map(lambda independent: self.complete(0, 0, independent), (True, False))
        self.assertEqual(a, b)
        self.assertEqual(a[0]['done'], 1)
        self.assertIn(a[0]['independent'], (0, 1))
        after = self.t.profile()
        self.assertGreater(after['walletVersion'], before['walletVersion'])
        before.update(dictionary=a, walletVersion=after['walletVersion'],
                      points=before['points'] + 2, earned=before['earned'] + 2)
        self.assertEqual(after, before)
        self.assertEqual(self.t.profile('bear'), bear)


if __name__ == '__main__':
    unittest.main()
