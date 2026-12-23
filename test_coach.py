"""Exercise coach progress and point awards on disposable Starlight profiles."""
from concurrent.futures import ThreadPoolExecutor
import unittest
from uuid import uuid4

import server
import test_server


class CoachTests(unittest.TestCase):
    def setUp(self):
        self.site = test_server.PracticeTests()
        self.site.setUp()
        self.addCleanup(self.site.doCleanups)

    def log(self, kid, area, lesson, clean=True, ticket=None):
        return self.site.post('coach', kid=kid, area=area, lesson=lesson,
                              clean=clean, ticket=ticket or uuid4().hex)

    def test_resume_and_report_without_affecting_active_round(self):
        t = self.site
        t.play(t.start())
        t.start(mode='flash', level=9)
        before = t.profile()
        self.assertEqual(self.log('fox', 'times', '9x8', False)['points'], 1)
        self.assertEqual(self.log('fox', 'times', '9x8')['points'], 1)
        self.assertEqual(self.log('fox', 'fingers', 'digits45')['points'], 5)
        fingers = self.log('bear', 'fingers', 'bumps')
        self.assertEqual(fingers['points'], 5)
        story = self.log('bear', 'stories', 'who', False)
        self.assertEqual(story['points'], 0)
        self.assertEqual(story['walletVersion'], fingers['walletVersion'])
        t.site = server.Site(t.site.path.parent)
        fox = t.profile()
        times = fox['coach']['times']['9x8']
        self.assertEqual((times['runs'], times['clean']), (2, 1))
        self.assertLess(times['missed'], times['latest'])
        self.assertEqual(fox['coach']['fingers']['digits45']['runs'], 1)
        self.assertGreater(fox['walletVersion'], before['walletVersion'])
        before.update(coach=fox['coach'], walletVersion=fox['walletVersion'],
                      points=before['points'] + 7, earned=before['earned'] + 7)
        self.assertEqual(before, fox)
        profile = t.profile('bear')
        self.assertEqual((profile['points'], profile['earned']), (5, 5))
        bear = profile['coach']
        self.assertNotIn('times', bear)
        self.assertEqual(bear['stories']['who']['clean'], 0)
        self.assertEqual(bear['fingers']['bumps']['clean'], 1)
        parent = t.post('parent/login', pin=t.pin)
        self.assertEqual({p['kid']: p['coach'] for p in parent['kids']},
                         {'bear': bear, 'fox': fox['coach']})
        self.assertEqual({p['kid']: p['daily'][-1]['points'] for p in parent['kids']},
                         {'fox': fox['earned'], 'bear': 5})
        self.assertEqual(parent['redemptions'], [])

    def test_finger_replays_fund_rewards_and_invalidate_old_previews(self):
        t = self.site
        t.post('parent/reward', t.login(), name='Pick a song', cost=5)
        first = self.log('fox', 'fingers', 'products')
        self.assertEqual((first['points'], first['balance'], first['earned']), (5, 5, 5))
        order = t.player_order()
        self.assertEqual(order['walletVersion'], first['walletVersion'])
        t.post('redeem', **order)
        again = self.log('fox', 'fingers', 'products', False)
        self.assertEqual((again['points'], again['balance'], again['earned']), (5, 5, 10))
        self.assertGreater(again['walletVersion'], first['walletVersion'])
        with self.assertRaises(server.Problem) as error:
            t.post('redeem', **order)
        self.assertEqual(error.exception.status, 409)
        report = t.post('parent/login', pin=t.pin)
        self.assertEqual(report['kids'][0]['daily'][-1]['points'], 10)
        self.assertEqual([row['name'] for row in report['redemptions']], ['Pick a song'])

    def test_idempotent_save_and_validation(self):
        ticket = uuid4().hex
        def save(_):
            return self.log('fox','times','12x12',True,ticket)
        with ThreadPoolExecutor(2) as pool:
            a, b = pool.map(save, range(2))
        self.assertEqual(a, b)
        self.assertEqual(a['coach']['times']['12x12']['runs'], 1)
        self.assertEqual((a['points'], a['balance'], a['earned']), (1, 1, 1))
        before = self.site.profile()
        self.assertEqual(before['walletVersion'], a['walletVersion'])
        self.assertEqual(before['points'], 1)
        with self.assertRaises(server.Problem):
            self.log('fox', 'times', '12x12', False, ticket)
        with self.assertRaises(server.Problem):
            self.log('bear', 'fingers', 'bumps', True, ticket)
        with self.assertRaises(server.Problem):
            self.site.post('coach', kid='fox', area='times', lesson='12x12',
                           clean=True, ticket=uuid4().hex, points=99)
        for args in [('bear','times','6x8'), ('fox','stories','who'),
                     ('bear','fingers','digits'), ('bear','stories','no'),
                     ('fox','times','5x12'), ('fox','times','6x13'),
                     ('fox','times','6x1'), ('fox','times','12x10',1),
                     ('fox','times','6x7',True,'bad'), ('fox',[],None)]:
            with self.subTest(args=args), self.assertRaises(server.Problem):
                self.log(*args)
        self.assertEqual(self.site.profile(), before)
        self.assertEqual(self.site.profile('bear')['points'], 0)

    def test_personalization_uses_real_multiplication_attempts(self):
        t = self.site
        self.assertEqual(t.profile()['coach']['prior'], {})
        for _ in range(4):
            current = t.start(mode='flash', level=8)
            while current:
                a = int(current['question']['prompt'].split()[0])
                current = t.answer(current, wrong=a>=6)['round']
        prior = t.profile()['coach']['prior']
        self.assertTrue(prior)
        self.assertTrue(any(False in tries for tries in prior.values()))
        for key, tries in prior.items():
            a, b = map(int, key.split('x'))
            self.assertIn(8, (a,b))
            self.assertGreaterEqual(a,b)
            self.assertGreaterEqual(b,2)
            self.assertLessEqual(len(tries),3)
            self.assertEqual(tries, [b<6]*len(tries))
