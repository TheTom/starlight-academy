"""Check quiz selection against synthetic lesson history."""
from collections import Counter
import json
import sqlite3
import unittest

import pop_quiz
import reading
import server


class DeckTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(server.SCHEMA)

    def history(self, kid, kind, level, prompts, *, mode='level', ended=20, passed=True):
        rid = str(self.db.total_changes)
        questions = [q if isinstance(q, dict) else dict(kind=kind, level=level, prompt=q,
                     answer='1', skill=f'{kind} {level}') for q in prompts]
        result = json.dumps(dict(completed=passed, total=len(prompts))) if passed is not None else None
        self.db.execute('INSERT INTO rounds VALUES (?,?,?,?,?,?,NULL,?,?,?)',
                        (rid, kid, kind, mode, level, 10, json.dumps(questions), ended, result))
        for i, q in enumerate(questions):
            self.db.execute("""INSERT INTO attempts
                VALUES (NULL,?,?,12,?,?,?,0,1,1,500)""",
                (rid, i, json.dumps(q), q['skill'], bool(passed)))
        return rid

    def test_starred_lessons_only_before_midnight(self):
        qs = [str(i) for i in range(24)]
        self.history('bear', 'math', 1, qs + qs)
        self.history('bear', 'math', 1, ['abandoned'], passed=None)
        self.history('bear', 'math', 1, ['busy'], ended=None)
        self.history('bear', 'math', 2, ['unfinished'], passed=False)
        self.history('bear', 'math', 2, ['too late'], ended=100)
        self.history('fox', 'math', 2, ['other player'])
        self.history('bear', 'chess', 1, ['rook'])
        self.history('bear', 'math', 1, ['review'], mode='review')
        self.history('bear', 'reading', 1, [dict(kind='reading', story=True, findLine=True, skill='line')])
        self.assertEqual(pop_quiz.deck(self.db, 'bear', 100), [])
        self.history('bear', 'math', 1, ['last'])
        picked = pop_quiz.deck(self.db, 'bear', 100)
        self.assertCountEqual([q['prompt'] for q in picked], qs + ['last'])

    def test_balanced_personal_mix_and_fresh_retry(self):
        for kid in ('bear', 'fox'):
            self.history(kid, 'typing', 1, list('fjdkalsgehitrnu'))
            self.history(kid, 'math', 1, [f'easy {i}' for i in range(25)])
            if kid == 'bear':
                for level in range(1, 4):
                    self.history(kid, 'reading', level, reading.questions(level, [], 5))
            else:
                self.history(kid, 'fractions', 1, [f'fractions {i}' for i in range(10)])
            for level in range(2, 12):
                subject = 'math' if kid == 'bear' or level <= 4 else 'fractions'
                self.history(kid, subject, level, [f'miss {level} {i}' for i in range(5)], passed=False)
                self.history(kid, subject, level, [f'pass {level} {i}' for i in range(5)])
            last = set()
            for _ in range(3):
                before = self.db.total_changes
                picked = pop_quiz.deck(self.db, kid, 100)
                self.assertEqual(before, self.db.total_changes)
                self.assertEqual(len(picked), 25)
                actual = Counter(q['kind'] for q in picked)
                self.assertEqual(actual, Counter(math=18, typing=5, reading=2) if kid == 'bear'
                                 else Counter(math=10, typing=5, fractions=10))
                review = [i for i, q in enumerate(picked) if q['prompt'].startswith('miss')]
                self.assertEqual(review, [1, 3, 6, 8, 11, 13, 16, 18, 21, 23])
                self.assertEqual(Counter(picked[i]['kind'] for i in review),
                                 Counter(math=10) if kid == 'bear' else Counter(math=3, fractions=7))
                for q in picked:
                    if q['kind'] == 'reading':
                        self.assertTrue(q['guided'] and not q['findLine'])
                        self.assertEqual(len(q['choices']), 2)
                        self.assertIn(q['answer'], q['choices'])
                prompts = {q['prompt'] for q in picked}
                self.assertEqual(len(prompts), 25)
                self.assertTrue(prompts.isdisjoint(last))
                last = prompts
                self.history(kid, 'mixed', 1, picked, mode='pop', ended=120)

    def test_challenge_rotates_facts_and_preserves_subjects(self):
        for kid in ('bear', 'fox'):
            for kind in ('math', 'typing', 'fractions'):
                self.history(kid, kind, 1, [f'{kind} easy {i}' for i in range(40)])
                self.history(kid, kind, 2, [f'{kind} miss {i}' for i in range(50)], passed=False)
                self.history(kid, kind, 2, [f'{kind} mastered {i}' for i in range(10)])
            for level in (1, 2, 3, 7):
                self.history(kid, 'reading', level, reading.questions(level, [], 5))
            self.history(kid, 'chess', 1, ['rook'])
            original = pop_quiz.deck(self.db, kid, 100)
            self.history(kid, 'mixed', 1, original, mode='pop')
            last = {q['prompt'] for q in original}
            used = last.copy()
            for attempt in range(7):
                before = self.db.total_changes
                picked = pop_quiz.challenge_deck(self.db, kid, 100)
                self.assertEqual(self.db.total_changes, before)
                expected = (Counter(math=18, typing=5, reading=2) if kid == 'bear'
                            else Counter(math=10, typing=5, fractions=10))
                self.assertEqual(Counter(q['kind'] for q in picked), expected)
                prompts = {q['prompt'] for q in picked}
                self.assertEqual(len(prompts), 25)
                self.assertTrue(prompts.isdisjoint(last))
                if attempt < 3:
                    self.assertTrue(prompts.isdisjoint(used))
                    self.assertEqual(sum(' miss ' in p for p in prompts), 12)
                for q in picked:
                    if q['kind'] == 'reading':
                        self.assertTrue(q['guided'] and not q['findLine'])
                        self.assertEqual(len(q['choices']), 2)
                self.history(kid, 'mixed', 2, picked, mode='pop', passed=False)
                used.update(prompts)
                last = prompts

    def test_challenge_reuses_only_as_many_old_facts_as_needed_even_after_quitting(self):
        self.history('fox', 'math', 1, [str(i) for i in range(24)] + ['3 + 8', '6 × 2'])
        self.history('fox', 'math', 1, ['8 + 3'], mode='pop', passed=False)
        self.history('fox', 'math', 2, ['2 × 6'], mode='pop', passed=None)
        self.history('fox', 'math', 2, ['unearned'], passed=False)
        self.history('fox', 'math', 3, ['today'], ended=110)
        self.assertEqual(pop_quiz.available(self.db, 'fox', 100), 25)
        retry = pop_quiz.challenge_deck(self.db, 'fox', 100)
        self.assertEqual(len(retry), 25)
        self.assertTrue({str(i) for i in range(24)}.issubset({q['prompt'] for q in retry}))
        picked = pop_quiz.challenge_deck(self.db, 'fox', 120)
        self.assertCountEqual([q['prompt'] for q in picked], [str(i) for i in range(24)] + ['today'])

    def test_practice_can_include_lessons_finished_after_launch(self):
        self.history('bear', 'math', 1, list('0123456789'), ended=120)
        self.assertEqual(pop_quiz.practice_deck(self.db, 'bear', 100), [])
        self.assertEqual(len(pop_quiz.practice_deck(self.db, 'bear', 100, history_cutoff=130)), 10)

    def test_warmup_from_familiar_and_tricky_lessons(self):
        for kid in ('bear', 'fox'):
            self.history(kid, 'math', 1, ['easy ' + str(i) for i in range(16)])
            self.history(kid, 'math', 2, ['tough ' + str(i) for i in range(4)], passed=False)
            self.history(kid, 'math', 2, ['got it'])
            self.history(kid, 'typing', 1, list('fjdkalsg'))
            self.history(kid, 'math', 3, ['too late'] * 5, ended=100)
            self.history(kid, 'math', 4, ['no star'] * 5, passed=False)
            self.history(kid, 'chess', 1, ['knight'] * 5)
            if kid == 'bear':
                self.history(kid, 'reading', 1, reading.questions(1, [], 5))
                self.history(kid, 'reading', 11, reading.questions(11, [], 5))
                expected = Counter(math=7, typing=2, reading=1)
            else:
                self.history(kid, 'fractions', 1, [f'fraction {i}' for i in range(12)])
                expected = Counter(math=4, typing=2, fractions=4)
            before = self.db.total_changes
            picked = pop_quiz.practice_deck(self.db, kid, 100)
            self.assertEqual(self.db.total_changes, before)
            self.assertEqual(len(picked), 10)
            self.assertEqual(Counter(q['kind'] for q in picked), expected)
            self.assertEqual(len({pop_quiz._key(q) for q in picked}), 10)
            self.assertTrue(picked[0]['prompt'].startswith('easy '))
            self.assertTrue(any(q['prompt'].startswith('tough ') for q in picked))
            for q in picked:
                self.assertNotIn(q['prompt'], ('too late', 'no star', 'knight'))
                if q['kind'] == 'reading':
                    self.assertTrue(q['guided'] and q['story'] and not q['findLine'])
                    self.assertEqual(len(q['choices']), 2)
                    self.assertIn(q['answer'], q['choices'])

    def test_prep_adapts_to_last_failed_quiz(self):
        def items(kind, level, n):
            return [dict(kind=kind, skill=f'{kind} {level}', level=level,
                         prompt=f'{kind} {level} item {i}', answer='1') for i in range(n)]

        math, typing = items('math', 1, 15), items('typing', 1, 5)
        fractions, other = items('fractions', 1, 12), items('fractions', 2, 8)
        for qs in (math, typing, fractions, other):
            self.history('fox', qs[0]['kind'], qs[0]['level'], qs)
        quiz = math[:10] + typing + fractions[:8] + other[:2]
        # An earlier try was all wrong. This time she only missed fractions
        # and corrected one typing prompt.
        self.history('fox', 'mixed', 1, quiz, mode='pop', ended=105, passed=False)
        rid = self.history('fox', 'mixed', 1, quiz, mode='pop', ended=115, passed=False)
        self.db.execute("UPDATE attempts SET correct=1, mistakes=(position=12) WHERE round_id=? AND position<15", (rid,))
        self.history('fox', 'mixed', 1, quiz, mode='pop', ended=125, passed=None)
        self.history('bear', 'mixed', 1, quiz, mode='pop', ended=135, passed=False)
        picked = pop_quiz.practice_deck(self.db, 'fox', 100)
        self.assertEqual(len(picked), pop_quiz.PRACTICE_SIZE)
        self.assertEqual(Counter(q['kind'] for q in picked), Counter(math=1, fractions=8, typing=1))
        self.assertIn(typing[2], picked)
        self.assertTrue(any(q in other[2:] for q in picked))
        self.assertTrue(any(q in fractions[8:] for q in picked))
        self.assertTrue(any(q in fractions[:8] for q in picked))
        self.assertEqual(len({q['prompt'] for q in picked}), 10)
        self.assertEqual(pop_quiz.practice_deck(self.db, 'bear', 100), [])

        # The first ten slots cannot cover all ten missed fraction questions
        # while reserving math and typing. The extended review can.
        final = pop_quiz.practice_deck(self.db, 'fox', 100, pop_quiz.FINAL_PRACTICE_SIZE)
        self.assertEqual(len(final), 15)
        self.assertEqual(len({pop_quiz._key(q) for q in final}), 15)
        self.assertIn(typing[2], final)
        self.assertGreaterEqual(sum(q['kind'] == 'fractions' for q in final), 10)
        self.assertTrue(any(q['kind'] == 'fractions' for q in final[10:]))

    def test_final_practice_requires_fifteen_distinct_eligible_facts(self):
        facts = [f'math {i}' for i in range(11)]
        self.history('bear', 'math', 1, facts + facts)
        self.history('bear', 'typing', 1, ['a', 's', 'd'])
        self.history('bear', 'chess', 1, ['knight'])
        # The first three-choice story now comes after the two-choice bridge.
        self.history('bear', 'reading', 11, reading.questions(11, [], 5))
        self.history('bear', 'math', 2, ['too late'], ended=100)
        self.history('bear', 'math', 3, ['no star'], passed=False)
        self.history('fox', 'math', 1, ['other player'])
        self.assertEqual(len(pop_quiz.practice_deck(self.db, 'bear', 100)), 10)
        self.assertEqual(pop_quiz.practice_deck(self.db, 'bear', 100, count=15), [])

        short = next(q for q in reading.questions(1, [], 5) if not q['findLine'])
        self.history('bear', 'reading', 1, [short])
        before = self.db.total_changes
        final = pop_quiz.practice_deck(self.db, 'bear', 100, count=15)
        self.assertEqual(self.db.total_changes, before)
        self.assertCountEqual([q['prompt'] for q in final], facts + ['a', 's', 'd', short['prompt']])
        story = next(q for q in final if q['kind'] == 'reading')
        self.assertTrue(story['story'] and story['guided'])
        self.assertEqual(len(story['choices']), 2)
        self.assertIn(story['answer'], story['choices'])


if __name__ == '__main__':
    unittest.main()
