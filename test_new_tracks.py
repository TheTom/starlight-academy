"""Cross-track integration with a throwaway copy of the normal database."""
import unittest
from unittest.mock import patch

import literacy
import server
import test_server


class LessonTests(unittest.TestCase):
    def setUp(self):
        self.site = test_server.PracticeTests()
        self.site.setUp()
        self.addCleanup(self.site.doCleanups)

    def test_profile_boundaries_and_invalid_submissions(self):
        t = self.site
        for kid, extra, other, levels, chess in [('bear', 'reading', 'fractions', 18, 16),
                                                 ('fox', 'fractions', 'reading', 30, 28)]:
            profile = t.profile(kid)
            self.assertNotIn(other, profile)
            self.assertEqual(len(profile[extra]['levels']), levels)
            self.assertEqual(len(profile['chess']['levels']), chess)
            self.assertTrue(profile[extra]['levels'][1]['locked'])
            for query in (dict(subject=other), dict(subject=extra, mode='timed'),
                          dict(subject=extra, level=2)):
                with self.assertRaises(server.Problem):
                    t.start(kid=kid, **query)
            active = t.start(extra, kid=kid)
            with self.assertRaises(server.Problem):
                t.post('answer', id=active['id'], index=0, answer='pretend')
            self.assertEqual(t.profile(kid)['active'], active)

    def test_fox_continues_from_original_final_lessons(self):
        t = self.site
        bear = t.profile('bear')
        lessons = server.lesson_list
        for subject, previous, total in [('fractions', 18, 30), ('chess', 16, 28)]:
            with self.subTest(subject=subject):
                # Earn the original stars before the longer course is visible.
                def original_course(kid, track):
                    rows = lessons(kid, track)
                    return rows[:previous] if kid == 'fox' and track == subject else rows

                with patch.object(server, 'lesson_list', original_course):
                    for level in range(1, previous + 1):
                        result = t.play(t.start(subject, level=level))
                    self.assertIsNone(result['unlocked'])
                    before = t.profile()
                    self.assertEqual(before[subject]['current'], previous)

                t.site = server.Site(t.site.path.parent)
                after = t.profile()
                self.assertEqual(after['points'], before['points'])
                self.assertEqual(after[subject]['levels'][:previous], before[subject]['levels'])
                self.assertEqual(after[subject]['current'], previous + 1)
                added = after[subject]['levels'][previous:]
                self.assertFalse(added[0]['locked'])
                self.assertTrue(all(row['locked'] for row in added[1:]))
                with self.assertRaises(server.Problem):
                    t.start(subject, level=previous + 2)

                for level in range(previous + 1, total + 1):
                    active = t.start(subject)
                    self.assertEqual(active['level'], level)
                    deck = t.questions(active)
                    self.assertEqual(len(deck), 5)
                    self.assertEqual({(q['kind'], q['level']) for q in deck}, {(subject, level)})
                    result = t.play(active)
                    self.assertTrue(result['completed'])
                    self.assertEqual(result['points'], 20)
                    self.assertEqual(result['unlocked'], level + 1 if level < total else None)

                with self.assertRaises(server.Problem):
                    t.start(subject, level=total + 1)
                replay = t.play(t.start(subject, level=previous + 1))
                self.assertTrue(replay['replay'])
                self.assertEqual(replay['points'], 5)
                final = t.profile()[subject]
                self.assertEqual(final['current'], total)
                self.assertTrue(all(row['completed'] and not row['locked'] for row in final['levels']))

                # Force the highest practiced level to exercise the new review deck.
                def latest(current, history):
                    return max(event['question']['level'] for event in history)

                with patch.object(server, 'review_level', latest):
                    review = t.start(subject, 'review')
                self.assertEqual({q['level'] for q in t.questions(review)}, {total})
                self.assertEqual(t.play(review)['points'], 10)
                self.assertEqual(t.profile()[subject], final)
                report = t.site.request('GET', '/api/parent', {}, t.login())[0]['kids'][0][subject]
                self.assertEqual((report['completed'], report['levels']), (total, total))

        for subject in ('chess', 'reading'):
            self.assertEqual(t.profile('bear')[subject], bear[subject])

    def test_story_needs_evidence_and_reading_counts_separately(self):
        t = self.site
        active = t.start('reading', kid='bear')
        self.assertEqual([q['findLine'] for q in t.questions(active)], [False]*4 + [True])
        for q in t.questions(active):
            self.assertNotIn('answer', active['question'])
            self.assertNotIn('evidence', active['question'])
            self.assertNotIn('_checks', active['question']['story'])
            self.assertTrue(active['question']['guided'])
            self.assertEqual(len(active['question']['choices']), 2)
            answer = q['answer'] if not q['findLine'] else next(a for a in q['choices'] if a != q['answer'])
            response = t.post('answer', id=active['id'], index=active['index'], answer=answer)
            self.assertEqual(q['evidence'], response['evidence'])
            active = response['round']
        self.assertFalse(response['result']['completed'])
        self.assertEqual(response['result']['accuracy'], 80)
        self.assertEqual(t.profile('bear')['reading']['current'], 1)
        result = t.play(t.start('reading', kid='bear'))
        self.assertEqual(result['unlocked'], 2)
        self.assertEqual(result['points'], 20)
        self.assertFalse(t.profile('bear')['family']['today']['bear']['math'])
        report = t.site.request('GET', '/api/parent', {}, t.login())[0]['kids'][1]['reading']
        self.assertEqual(report['storyCorrect'], 9)
        self.assertEqual(report['evidenceTotal'] - report['evidenceCorrect'], 1)
        self.assertEqual(t.play(t.start('reading', kid='bear', level=1))['points'], 5)

    def test_letters_and_spelling(self):
        t = self.site
        seen = set()
        for n in range(1, 12):
            active = t.start('reading', 'drill', 'bear', level=n)
            deck = t.questions(active)
            self.assertEqual(len(set(q['answer'] for q in deck)), 5)
            for q in deck:
                self.assertEqual(len(set(q['choices'])), 3)
                self.assertIn(q['answer'], q['choices'])
                if n < 5:
                    self.assertEqual(q['letter'].swapcase(), q['answer'])
                else:
                    seen.add(q['answer'])
                    self.assertEqual(q['prompt'].count('___'), 1)
                    spoken = q['prompt'].replace('___', q['answer'])
                    self.assertEqual(q['dictation'], f"{q['answer']}. {spoken} {q['answer']}.")
                    self.assertIn('dictation', active['question'])
                    self.assertNotIn('answer', active['question'])
            self.assertEqual(t.play(active)['points'], 10)
        self.assertEqual(len(seen), 30)
        self.assertEqual(seen, {card[0] for card in literacy.CARDS})
        self.assertEqual(t.profile('bear')['reading']['current'], 1)
        review = t.start('reading', 'review', 'bear')
        self.assertIn('story', review['question'])
        self.assertTrue(review['question']['guided'])
        self.assertEqual([q['findLine'] for q in t.questions(review)], [False]*4 + [True])

    def test_fractions_family_checkpoints_and_replay(self):
        t = self.site
        self.assertEqual(t.play(t.start('fractions'))['unlocked'], 2)
        self.assertTrue(t.play(t.start('fractions', level=1))['typingDue'])
        t.play(t.start('typing'))
        self.assertEqual(t.profile()['family']['days']['fox'], 1)
        t.play(t.start('math'))
        t.play(t.start('fractions', 'review'))
        checkpoint = t.start('fractions', 'checkpoint')
        self.assertEqual({q['kind'] for q in t.questions(checkpoint)}, {'typing', 'math', 'fractions'})
        self.assertEqual(t.play(checkpoint)['points'], 0)
        self.assertEqual(t.profile()['fractions']['current'], 2)
