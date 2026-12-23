"""Exercise Bear's unscored chess path against a temporary Starlight site."""
import unittest

import first_moves
import server
import test_server


class FirstMovesTests(unittest.TestCase):
    def setUp(self):
        self.t = test_server.PracticeTests()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)

    def play(self, action='start', lesson='rook', kid='bear', **options):
        data = dict(kid=kid, action=action, lesson=lesson, **options)
        return self.t.site.request('POST', '/api/first-moves', data)[0]

    def move(self, state, correct=True):
        task = state['current']
        squares = (f + r for f in 'abcde' for r in '12345')
        square = next(s for s in squares if first_moves.grade(task, s)['correct'] == correct)
        reply = self.play('try', task['lesson'], id=task['id'], square=square)
        self.assertEqual(reply['correct'], correct)
        self.assertTrue(reply['feedback'])
        return reply

    def test_miss_and_help_each_restart_the_pair_on_a_fresh_board(self):
        state = self.play()['firstMoves']
        for action in ('miss', 'help'):
            self.assertTrue(state['current']['free'])
            state = self.move(state)['firstMoves']
            self.assertEqual(state['streak'], 1)
            self.assertFalse(state['current']['free'])
            self.t.site = server.Site(self.t.site.path.parent)
            self.assertEqual(self.t.profile('bear')['chess']['firstMoves'], state)
            self.assertEqual(self.play()['firstMoves'], state)
            old_id = state['current']['id']
            reply = self.play('help', id=old_id) if action == 'help' else self.move(state, False)
            self.assertFalse(reply['finished'])
            state = reply['firstMoves']
            self.assertNotEqual(state['current']['id'], old_id)
            self.assertEqual(state['streak'], 0)
            self.assertEqual(state['done'], [])

    def test_invalid_stale_and_locked_requests_never_advance(self):
        state = self.play()['firstMoves']
        old_id = state['current']['id']
        state = self.move(state)['firstMoves']
        for action in ('try', 'help'):
            with self.assertRaises(server.Problem) as error:
                self.play(action, id=old_id, square='a1')
            self.assertEqual(error.exception.status, 409)
        for square in (None, [], 4, '', 'a0', 'e6', 'f1', 'h8', 'a1a2'):
            with self.assertRaises(server.Problem):
                self.play('try', id=state['current']['id'], square=square)
        for data in (dict(kid='fox'), dict(lesson='bishop'), dict(lesson='unknown'),
                     dict(action='finish'), dict(action='help')):
            with self.assertRaises(server.Problem):
                self.play(**data)
        self.assertEqual(self.t.profile('bear')['chess']['firstMoves'], state)

    def test_unlock_replay_and_keep_earned_stars_and_points(self):
        self.t.play(self.t.start('chess', kid='bear'))
        before = self.t.profile('bear')
        fox = self.t.profile('fox')
        self.assertNotIn('firstMoves', fox['chess'])
        self.assertEqual(before['chess'].pop('firstMoves'), dict(done=[], current=None, streak=0))
        done = []
        for lesson in (*first_moves.LESSONS, 'rook'):
            reply = self.move(self.play(lesson=lesson)['firstMoves'])
            self.assertFalse(reply['finished'])
            self.assertEqual(reply['firstMoves']['done'], done)
            reply = self.move(reply['firstMoves'])
            self.assertTrue(reply['finished'])
            if lesson not in done:
                done.append(lesson)
            self.assertEqual(reply['firstMoves'], dict(done=done, current=None, streak=0))
        self.move(self.play()['firstMoves'])
        switched = self.play(lesson='bishop')['firstMoves']
        self.assertEqual(switched['streak'], 0)
        self.assertEqual(switched['done'], done)
        after = self.t.profile('bear')
        self.assertEqual(after['chess'].pop('firstMoves'), switched)
        self.assertEqual(after, before)
        self.assertEqual(self.t.profile('fox'), fox)
        for child in self.t.post('parent/login', pin=self.t.pin)['kids']:
            if child['kid'] == 'bear':
                self.assertEqual(child['chess']['firstMoves'], switched)
                self.assertEqual(child['chess']['completed'], 1)
            else:
                self.assertNotIn('firstMoves', child['chess'])


if __name__ == '__main__':
    unittest.main()
