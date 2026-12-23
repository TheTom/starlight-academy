"""Fox and Bear play on two clients backed by one temporary Starlight site."""
from concurrent.futures import ThreadPoolExecutor
import unittest

from finish_positions import FINISH
import server
import test_server


class ChessMatchTests(unittest.TestCase):
    def setUp(self):
        self.t = test_server.PracticeTests()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        for kid in server.KIDS:
            for index, puzzle in enumerate(FINISH[kid]):
                self.t.post('chess-finish', kid=kid, index=index, to=puzzle['answer'])
        self.match = self.read()

    def read(self):
        return self.t.site.request('GET', '/api/chess-match', {})[0]

    def send(self, kid, action, **params):
        body = dict(id=self.match['id'], version=self.match['version'], kid=kid, action=action)
        body.update(params)
        return self.t.site.request('POST', '/api/chess-match', body)[0]

    def play(self, kid, action, **params):
        self.match = self.send(kid, action, **params)
        return self.match

    def reject(self, kid, action, **params):
        with self.assertRaises(server.Problem):
            self.send(kid, action, **params)
        self.assertEqual(self.read(), self.match)

    def start(self):
        self.assertEqual(self.play('fox', 'ready')['state'], 'waiting')
        self.assertEqual(self.play('bear', 'ready')['state'], 'playing')
        self.assertFalse(self.match['shared'])

    def test_each_player_must_be_ready_and_invitation_can_be_canceled(self):
        self.assertEqual(self.match['state'], 'idle')
        self.assertEqual(self.match['score'], dict(fox=0, bear=0, draws=0))
        self.reject('guest', 'ready')
        self.reject('fox', 'move', move='e2e4')
        for kid in ('fox', 'bear'):
            invitation = self.play('fox', 'ready')
            self.assertEqual((invitation['state'], invitation['ready']), ('waiting', 'fox'))
            self.reject('fox', 'ready')
            self.reject('bear', 'move', move='e2e4')
            self.assertEqual(self.play(kid, 'cancel')['state'], 'idle')
        self.play('fox', 'ready')
        self.reject('bear', 'ready', id=invitation['id'], version=invitation['version'])
        self.assertEqual(self.play('bear', 'ready')['state'], 'playing')
        self.assertEqual(self.match['white'], 'bear')
        self.reject('fox', 'cancel')
        self.reject('fox', 'move', move='e2e4')
        self.play('bear', 'move', move='e2e4')

    def test_old_shared_screen_request_cannot_join_for_the_other_player(self):
        self.play('bear', 'ready')
        self.reject('bear', 'ready')
        self.reject('bear', 'ready', shared=True)
        self.reject('fox', 'ready', shared=True)
        self.assertEqual(self.play('fox', 'ready')['state'], 'playing')
        self.assertFalse(self.match['shared'])

    def test_illegal_and_stale_actions_cannot_change_or_replace_an_active_game(self):
        self.start()
        start = self.match
        self.reject('fox', 'ready')
        self.reject('bear', 'finish', winner='bear')
        self.reject('fox', 'move', move='e2e4')
        for move in ('e2e5', 'e2e4q', 'e7e5', 'not a move', None):
            self.reject('bear', 'move', move=move)
        self.reject('bear', 'move', move='e2e4', id=start['id'] + 1)
        self.play('bear', 'move', move='e2e4')
        self.reject('bear', 'move', move='e7e5')
        self.reject('fox', 'move', move='e7e5', version=start['version'])
        self.t.site = server.Site(self.t.site.path.parent)
        self.assertEqual(self.read(), self.match)
        self.assertEqual(self.play('fox', 'move', move='e7e5')['moves'], ['e2e4', 'e7e5'])

    def test_duplicate_checkmate_counts_once_and_colors_alternate(self):
        self.start()
        for kid, move in [('bear', 'f2f3'), ('fox', 'e7e5'), ('bear', 'g2g4')]:
            self.play(kid, 'move', move=move)
        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = [pool.submit(self.send, 'fox', 'move', move='d8h4') for _ in range(2)]
        errors = [f.exception() for f in replies if f.exception()]
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], server.Problem)
        self.match = self.read()
        self.assertEqual((self.match['state'], self.match['reason'], self.match['winner']),
                         ('finished', 'checkmate', 'fox'))
        self.assertEqual(self.match['score'], dict(fox=1, bear=0, draws=0))
        self.reject('bear', 'move', move='h2h3')
        self.reject('fox', 'resign')
        self.start()
        self.assertEqual((self.match['white'], self.match['moves']), ('fox', []))
        self.play('fox', 'move', move='e2e4')
        self.play('bear', 'move', move='e7e5')
        result = self.play('fox', 'resign')
        self.assertEqual((result['state'], result['reason'], result['winner']),
                         ('finished', 'resign', 'bear'))
        self.t.site = server.Site(self.t.site.path.parent)
        self.assertEqual(self.read()['score'], dict(fox=1, bear=1, draws=0))

    def test_agree_to_stop_without_scoring_or_agree_to_a_draw(self):
        self.start()
        self.reject('bear', 'resign')
        self.reject('fox', 'offer', kind='draw')
        self.play('bear', 'move', move='d2d4')
        self.reject('fox', 'resign')
        self.reject('fox', 'offer', kind='draw')
        self.play('fox', 'move', move='d7d5')
        for kid in ('fox', 'bear'):
            self.play('fox', 'offer', kind='stop')
            self.assertEqual(self.match['offer'], dict(kind='stop', kid='fox'))
            self.reject('fox', 'accept')
            self.reject('bear', 'move', move='c2c4')
            self.assertIsNone(self.play(kid, 'decline')['offer'])
        self.play('fox', 'offer', kind='stop')
        stopped = self.play('bear', 'accept')
        self.assertEqual(stopped['state'], 'idle')
        self.assertEqual(stopped['score'], dict(fox=0, bear=0, draws=0))
        self.start()
        white = self.match['white']
        black = 'fox' if white == 'bear' else 'bear'
        self.play(white, 'move', move='e2e4')
        self.play(black, 'move', move='e7e5')
        self.play('bear', 'offer', kind='draw')
        self.reject('bear', 'accept')
        result = self.play('fox', 'accept')
        self.assertEqual((result['state'], result['reason'], result['winner']),
                         ('finished', 'agreement', None))
        self.assertEqual(result['score'], dict(fox=0, bear=0, draws=1))
        self.reject('fox', 'accept')

    def test_threefold_repetition_survives_refresh(self):
        self.start()
        for _ in range(2):
            for kid, move in [('bear', 'g1f3'), ('fox', 'g8f6'), ('bear', 'f3g1'), ('fox', 'f6g8')]:
                self.play(kid, 'move', move=move)
            self.t.site = server.Site(self.t.site.path.parent)
            self.match = self.read()
        self.assertEqual((self.match['state'], self.match['reason'], self.match['winner']),
                         ('finished', 'repetition', None))
        self.assertEqual(self.match['score'], dict(fox=0, bear=0, draws=1))

    def test_result_does_not_spend_points_or_change_progress(self):
        for kid in server.KIDS:
            self.t.play(self.t.start('chess', kid=kid))
        before = {kid: self.t.profile(kid) for kid in server.KIDS}
        self.start()
        self.play('bear', 'move', move='e2e4')
        self.play('fox', 'move', move='c7c5')
        self.play('bear', 'resign')
        for kid in server.KIDS:
            after = self.t.profile(kid)
            for field in ('points', 'earned', 'walletVersion', 'redemptions', 'rounds', 'today',
                          'checkpoint', 'family', 'popQuiz', 'active'):
                self.assertEqual(after[field], before[kid][field], (kid, field))
            self.assertEqual(after['chess']['levels'], before[kid]['chess']['levels'])


if __name__ == '__main__':
    unittest.main()
