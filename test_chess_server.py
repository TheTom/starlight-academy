"""Exercise both chess paths and mixed review on a temporary Starlight site."""
import unittest

import curriculum
import server
import test_server


class ChessServerTests(unittest.TestCase):
    def setUp(self):
        self.site = test_server.PracticeTests()
        self.site.setUp()
        self.addCleanup(self.site.doCleanups)

    def test_both_tracks_and_resume(self):
        t = self.site
        for kid in server.KIDS:
            with self.subTest(kid=kid):
                p = t.profile(kid)
                chess = p['chess']
                self.assertEqual(chess['current'], 1)
                self.assertFalse(chess['drills'])
                self.assertTrue(chess['levels'][1]['locked'])
                for mode in ('mix', 'timed', 'drill', 'flash', 'checkpoint'):
                    with self.assertRaises(server.Problem):
                        t.start('chess', mode, kid, level=1)
                with self.assertRaises(server.Problem):
                    t.start('chess', kid=kid, level=2)

                active = t.start('chess', kid=kid)
                self.assertEqual(active['count'], 5)
                with self.assertRaises(server.Problem):
                    t.post('answer', id=active['id'], index=0, answer='not an option')
                self.assertEqual(t.profile(kid)['active'], active)
                for i, q in enumerate(t.questions(active)):
                    self.assertEqual(active['subject'], 'chess')
                    self.assertNotIn('answer', active['question'])
                    self.assertNotIn('explain', active['question'])
                    answer = q['answer'] if i else next(a for a in q['choices'] if a != q['answer'])
                    body = dict(id=active['id'], index=i, answer=answer)
                    reply = t.post('answer', **body)
                    self.assertEqual(t.post('answer', **body), reply)
                    self.assertEqual(reply['explain'], q['explain'])
                    self.assertEqual(reply['correct'], i != 0)
                    active = reply['round']
                    if i == 0:
                        t.site = server.Site(t.site.path.parent)
                        self.assertEqual(t.profile(kid)['active'], active)
                self.assertEqual(reply['result']['unlocked'], 2)
                self.assertEqual(reply['result']['points'], 18)
                replay = t.play(t.start('chess', kid=kid, level=1))
                self.assertEqual(replay['points'], 5)
                after = t.profile(kid)
                self.assertEqual(after['points'], 23)
                self.assertFalse(after['typingDue'])
                self.assertEqual(after['family'], p['family'])
                self.assertEqual(after['chess']['current'], 2)
                self.assertEqual(after[server.extra_subject(kid)]['current'], 1)
        for child in t.post('parent/login', pin=t.pin)['kids']:
            self.assertEqual(child['chess']['completed'], 1)
            self.assertEqual(child['chess']['correct'], 9)
            self.assertEqual(child['chess']['total'], 10)
            self.assertEqual({s['subject'] for s in child['skills']}, {'chess'})

    def test_review_uses_only_practiced_levels_and_keeps_rewards_separate(self):
        t = self.site
        review = t.start('chess', 'review', 'bear')
        self.assertEqual(review['level'], 1)
        self.assertEqual(t.play(review)['points'], 10)
        self.assertEqual(t.profile('bear')['chess']['current'], 1)
        t.play(t.start('chess', kid='bear'))
        review = t.start('chess', 'review', 'bear')
        self.assertEqual({q['level'] for q in t.questions(review)}, {1})
        self.assertEqual(review['level'], 1)
        saved = t.answer(review)['round']
        self.assertEqual(t.start('chess', 'review', 'bear'), saved)
        t.play(saved)
        self.assertEqual(t.profile('bear')['chess']['current'], 2)
        self.assertEqual(t.profile('fox')['chess']['current'], 1)

    def test_missed_cards_suggest_a_skill_without_unlocking_a_level(self):
        t = self.site
        kid = 'bear'
        for _ in range(2):
            active = t.start('chess', kid=kid)
            for q in t.questions(active):
                wrong = next(a for a in q['choices'] if a != q['answer'])
                reply = t.post('answer', id=active['id'], index=active['index'], answer=wrong)
                active = reply['round']
            self.assertFalse(reply['result']['completed'])
            self.assertEqual(reply['result']['points'], 0)
        track = t.profile(kid)['chess']
        self.assertEqual(track['current'], 1)
        self.assertEqual(track['focus'], [track['levels'][0]['skill']])
        self.assertFalse(t.profile('fox')['chess']['focus'])

    def test_chess_in_an_fox_checkpoint(self):
        t = self.site
        for subject in ('typing', 'math', 'chess', 'fractions', 'chess'):
            t.play(t.start(subject))
        p = t.profile()
        self.assertTrue(p['typingDue'])
        active = t.start('chess', 'checkpoint')
        deck = t.questions(active)
        self.assertEqual(len(deck), 5)
        self.assertEqual({q['kind'] for q in deck}, {'math', 'typing', 'fractions', 'chess'})
        for q in deck:
            self.assertEqual(active['subject'], q['kind'])
            self.assertNotIn('answer', active['question'])
            self.assertNotIn('explain', active['question'])
            reply = t.answer(active)
            if q['kind'] == 'chess':
                self.assertEqual(reply['explain'], q['explain'])
            active = reply['round']
        self.assertEqual(reply['result']['points'], 0)
        after = t.profile()
        for key in ('family', 'points', 'typingDue'):
            self.assertEqual(after[key], p[key])
        self.assertEqual(after['chess']['levels'], p['chess']['levels'])

    def test_recurring_diagrams_are_distinct_and_leave_room_for_other_tracks(self):
        rook = dict(kind='chess', level=1, prompt='Move the rook.', answer='c4',
                    board={'a4': 'R'}, **{'from': 'a4'})
        blocked = dict(rook, board={'a4': 'R', 'd4': 'P'})
        misses = [dict(question=q, correct=False) for q in (rook, blocked)]
        self.assertFalse(curriculum.recurring(misses))
        history = misses * 2 + [
            dict(question=dict(kind=k, prompt=k, answer='1'), correct=True)
            for k in ('fractions', 'typing', 'math')]
        deck = server.review_deck(history)
        self.assertEqual(len(deck), 5)
        self.assertEqual({q['kind'] for q in deck}, {'chess', 'fractions', 'typing', 'math'})
        self.assertIn(rook, deck)
        self.assertIn(blocked, deck)
        clean = [dict(question=rook, correct=True)] * 2
        self.assertEqual(curriculum.recurring(clean + history), [blocked])


if __name__ == '__main__':
    unittest.main()
