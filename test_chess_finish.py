"""Finishing review and the two-player invitation gate on an isolated site."""
from concurrent.futures import ThreadPoolExecutor
import unittest

from finish_positions import FINISH
import server
import test_server


class FinishingReviewTests(unittest.TestCase):
    def setUp(self):
        self.t = test_server.PracticeTests()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)

    def review(self, kid):
        return self.t.site.request('GET', '/api/chess-finish', dict(kid=kid))[0]

    def solve(self, kid, index):
        return self.t.post('chess-finish', kid=kid, index=index, to=FINISH[kid][index]['answer'])

    def board(self):
        return self.t.site.request('GET', '/api/chess-match', {})[0]

    def play(self, kid, action, **params):
        board = self.board()
        body = dict(id=board['id'], version=board['version'], kid=kid, action=action, **params)
        return self.t.site.request('POST', '/api/chess-match', body)[0]

    def assert_locked(self):
        before = self.board()
        for kid in server.KIDS:
            with self.assertRaises(server.Problem):
                self.play(kid, 'ready', finishing=dict(fox=True, bear=True))
            self.assertEqual(self.board(), before)

    def test_wrong_moves_explain_without_advancing_and_each_child_has_a_separate_save(self):
        for kid in server.KIDS:
            for index, puzzle in enumerate(FINISH[kid]):
                current = self.review(kid)
                self.assertEqual((current['kid'], current['index'], current['total']), (kid, index, 4))
                self.assertFalse(current['done'])
                challenge = current['challenge']
                self.assertEqual(challenge['origin'], puzzle['origin'])
                self.assertEqual(challenge['pieces'], puzzle['pieces'])
                self.assertCountEqual(challenge['targets'], puzzle['options'])
                self.assertNotIn('answer', challenge)
                self.assertNotIn('options', challenge)

                wrong = next(to for to in challenge['targets'] if to != puzzle['answer'])
                feedback = self.t.post('chess-finish', kid=kid, index=index, to=wrong)
                self.assertFalse(feedback['correct'])
                self.assertEqual(feedback['explanation'], puzzle['options'][wrong])
                self.assertEqual(self.review(kid), current)
                result = self.solve(kid, index)
                self.assertTrue(result['correct'])
                self.assertEqual(result['explanation'], puzzle['options'][puzzle['answer']])
                self.assertEqual(result['index'], index + 1)
                self.assertEqual(result['done'], index == 3)
                self.t.site = server.Site(self.t.site.path.parent)
                restored = self.review(kid)
                if result['done']:
                    self.assertIsNone(result['challenge'])
                    self.assertTrue(restored['done'])
                    self.assertEqual(restored['index'], 0)
                else:
                    self.assertEqual(restored['index'], index + 1)
                    self.assertEqual(restored['challenge'], result['challenge'])

    def test_both_must_finish_and_replay_never_relocks(self):
        self.assertEqual(self.board()['finishing'], dict(fox=False, bear=False))
        self.assert_locked()
        for index in range(4):
            self.solve('bear', index)
        self.assertEqual(self.board()['finishing'], dict(fox=False, bear=True))
        self.assert_locked()
        for index in range(3):
            self.solve('fox', index)
        self.assert_locked()
        self.solve('fox', 3)
        self.t.site = server.Site(self.t.site.path.parent)
        replay = self.review('bear')['challenge']
        wrong = next(to for to in replay['targets'] if to != FINISH['bear'][0]['answer'])
        self.assertTrue(self.t.post('chess-finish', kid='bear', index=0, to=wrong)['done'])
        self.assertTrue(self.solve('fox', 2)['done'])
        self.assertEqual(self.board()['finishing'], dict(fox=True, bear=True))
        self.assertEqual(self.play('bear', 'ready')['state'], 'waiting')
        self.assertEqual(self.play('fox', 'ready')['state'], 'playing')

    def test_invalid_skipped_and_duplicate_answers_cannot_jump_ahead(self):
        first = self.review('fox')
        with self.assertRaises(server.Problem):
            self.review('guest')
        for kid, index, target in [('guest', 0, 'a1'), ('fox', 3, FINISH['fox'][3]['answer']),
                                   ('fox', False, FINISH['fox'][0]['answer']),
                                   ('fox', -1, 'a1'), ('fox', 4, 'a1'), ('fox', 0, 'z9'),
                                   ('fox', 0, None), ('fox', 0, [])]:
            with self.subTest(kid=kid, index=index, target=target):
                with self.assertRaises(server.Problem):
                    self.t.post('chess-finish', kid=kid, index=index, to=target)
                self.assertEqual(self.review('fox'), first)
        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(self.solve, 'fox', 0) for _ in range(2)]
        errors = [request.exception() for request in requests if request.exception()]
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], server.Problem)
        self.assertEqual(self.review('fox')['index'], 1)
        self.assertEqual(self.review('bear')['index'], 0)
        self.assert_locked()

    def test_game_already_started_can_finish_but_next_game_waits_for_review(self):
        # Simulate a two-device game saved by the previous app version.
        with server.transaction(self.t.site.path) as db:
            db.execute("""INSERT INTO chess_matches(version,state,white,shared,moves,updated)
                          VALUES (5,'playing','bear',0,'["f2f3","e7e5","g2g4"]',0)""")
        result = self.play('fox', 'move', move='d8h4')
        self.assertEqual(result['reason'], 'checkmate')
        self.assertEqual(result['score'], dict(fox=1, bear=0, draws=0))
        self.assert_locked()
        for kid in server.KIDS:
            for index in range(4):
                self.solve(kid, index)
        self.assertEqual(self.board()['score'], result['score'])
        self.assertEqual(self.play('fox', 'ready')['white'], 'fox')
        self.assertEqual(self.play('bear', 'ready')['state'], 'playing')

    def test_pending_invitation_from_an_older_version_cannot_skip_review(self):
        with server.transaction(self.t.site.path) as db:
            db.execute("""INSERT INTO chess_matches(version,state,white,ready,shared,moves,updated)
                          VALUES (1,'waiting','bear','fox',0,'[]',0)""")
        self.assert_locked()
        for index in range(4):
            self.solve('bear', index)
        self.assert_locked()
        self.assertEqual(self.play('fox', 'cancel')['state'], 'idle')
        self.assert_locked()

    def test_solving_does_not_award_points_or_interrupt_lessons(self):
        for kid in server.KIDS:
            self.t.play(self.t.start('math', kid=kid))
            self.t.answer(self.t.start('chess', kid=kid))
        before = {kid: self.t.profile(kid) for kid in server.KIDS}
        for kid in server.KIDS:
            for index in range(4):
                self.solve(kid, index)
        for kid in server.KIDS:
            after = self.t.profile(kid)
            self.assertEqual(before[kid]['chess'].pop('finishing'), dict(solved=0, total=4, done=False))
            self.assertEqual(after['chess'].pop('finishing'), dict(solved=4, total=4, done=True))
            old = before[kid].pop('achievements')
            new = after.pop('achievements')
            self.assertEqual([b['id'] for a,b in zip(old,new) if a!=b], [4,14])
            self.assertEqual(new[4]['earnedAt'], self.t.now)
            self.assertEqual(new[14]['current'], old[14]['current'] + 1)
            self.assertEqual(before[kid], after)
        self.assertEqual(self.board()['score'], dict(fox=0, bear=0, draws=0))


if __name__ == '__main__':
    unittest.main()
