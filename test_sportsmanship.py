"""Parent-controlled chess deductions on an isolated practice site."""
from concurrent.futures import ThreadPoolExecutor
import unittest

import server
import test_server


class SportsmanshipTests(unittest.TestCase):
    def setUp(self):
        self.t = test_server.PracticeTests()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        self.token = self.t.login()
        for kid in server.KIDS:
            self.t.play(self.t.start(kid=kid))

    def preview(self, kid='fox', amount=5):
        report = self.t.site.request('GET', '/api/parent', {}, self.token)[0]
        player = next(k for k in report['kids'] if k['kid'] == kid)
        return dict(kid=kid, points=player['points'], walletVersion=player['walletVersion'], amount=amount)

    def deduct(self, **data):
        return self.t.post('parent/sportsmanship', self.token, **data)

    def test_parent_only_and_valid_amount(self):
        preview = self.preview()
        with self.assertRaises(server.Problem) as error:
            self.t.post('parent/sportsmanship', **preview)
        self.assertEqual(error.exception.status, 401)
        with self.assertRaises(server.Problem):
            self.t.post('sportsmanship', **preview)
        for field in preview:
            with self.subTest(missing=field), self.assertRaises(server.Problem):
                self.deduct(**{key: value for key, value in preview.items() if key != field})
        for change in [dict(amount=n) for n in (-1, 0, True, 1.25, '3', 21)] + [
                dict(kid='both'), dict(points=99), dict(walletVersion=0)]:
            with self.subTest(change=change), self.assertRaises(server.Problem):
                self.deduct(**dict(preview, **change))
        self.assertEqual(self.preview(), preview)
        self.assertEqual(self.t.profile()['deductions'], [])
        self.t.post('parent/logout', self.token)
        with self.assertRaises(server.Problem) as error:
            self.deduct(**preview)
        self.assertEqual(error.exception.status, 401)

    def test_only_selected_balance_changes_and_deduction_persists(self):
        fox = self.t.profile()
        bear = self.t.profile('bear')
        result = self.deduct(**self.preview('bear', 20))
        self.assertEqual(result['redemptions'], [])
        student = next(k for k in result['kids'] if k['kid'] == 'bear')
        self.assertEqual((student['points'], student['earned']), (0, 20))
        self.t.site = server.Site(self.t.site.path.parent)
        after = self.t.profile('bear')
        self.assertEqual(after['deductions'], [dict(id=after['walletVersion'], cost=20, at=int(self.t.now))])
        self.assertEqual(student['deductions'], after['deductions'])
        self.assertEqual(after, dict(bear, points=0, deductions=student['deductions'],
                                     walletVersion=student['walletVersion']))
        self.assertEqual(self.t.profile(), fox)

    def test_one_debit_for_simultaneous_clicks_and_old_previews_stay_invalid(self):
        preview = self.preview()
        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(self.deduct, **preview) for _ in range(2)]
        errors = [request.exception() for request in requests if request.exception()]
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], server.Problem)
        self.assertEqual(errors[0].status, 409)
        self.assertEqual(self.t.profile()['points'], 15)
        self.t.play(self.t.start(level=1))
        self.assertEqual(self.t.profile()['points'], preview['points'])
        with self.assertRaises(server.Problem):
            self.deduct(**preview)
        self.assertEqual(len(self.t.profile()['deductions']), 1)

    def test_real_reward_with_identical_name_is_still_a_reward(self):
        items = self.t.post('parent/reward', self.token, name='Chess sportsmanship', cost=5)
        reward = items['rewards'][0]
        preview = self.t.player_order()
        self.deduct(**self.preview())
        with self.assertRaises(server.Problem):
            self.t.post('redeem', **preview)
        redemption = self.t.post('redeem', **self.t.player_order())['receipt']
        dashboard = self.deduct(**self.preview())
        self.assertEqual(dashboard['redemptions'],
                         [dict(kid='fox', name=reward['name'], cost=5, at=int(self.t.now))])
        profile = self.t.profile()
        self.assertEqual(profile['points'], 5)
        self.assertEqual([r['id'] for r in profile['redemptions']], [redemption['id']])
        newer, older = profile['deductions']
        self.assertLess(older['id'], redemption['id'])
        self.assertGreater(newer['id'], redemption['id'])
