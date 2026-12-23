"""Exercise the quiz, personal practice, retry clock and award on an isolated site."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import unittest
from unittest.mock import patch

import server
import test_server


DAY = '2024-01-01'
OPEN = datetime(2024, 1, 1).timestamp()
CLOSE = datetime(2024, 1, 8).timestamp()
CHALLENGE_DAY = '2024-01-08'
CHALLENGE_OPEN = datetime(2024, 1, 8).timestamp()
WAIT = 60 * 60


def sample_deck(db, kid, cutoff):
    # A long typing prompt must carry the same weight as one math question.
    questions = [dict(kind='math', prompt=f'{n} + 1', answer=str(n + 1),
                      skill='One more', hint='Count on one.') for n in range(24)]
    questions.append(dict(kind='typing', prompt='fj fj fj fj', answer='fj fj fj fj',
                          skill='F and J', hint='Use your index fingers.'))
    return questions


def sample_practice(db, kid, cutoff, count, history_cutoff=None):
    return sample_deck(db, kid, cutoff)[-count:]


class WeeklyQuizTests(unittest.TestCase):
    def test_new_profiles_can_unlock_and_pass_using_this_weeks_lessons(self):
        t = test_server.PracticeTests()
        t.setUp()
        self.addCleanup(t.doCleanups)
        t.now = OPEN + 3600
        for kid in server.KIDS:
            with self.subTest(kid=kid):
                self.assertEqual(t.profile(kid)['popQuiz']['available'], 0)
                for mode in ('prep', 'pop'):
                    with self.assertRaises(server.Problem):
                        t.start(mode=mode, kid=kid)
                for _ in range(12):
                    t.play(t.start(kid=kid))
                    t.now += 1
                    if t.profile(kid)['popQuiz']['available'] == 25:
                        break
                self.assertEqual(t.profile(kid)['popQuiz']['available'], 25)
                self.assertEqual(t.play(t.start(mode='prep', kid=kid))['points'], 0)
                first = t.play(t.start(mode='pop', kid=kid), errors=4)
                self.assertFalse(first['completed'])
                second = t.play(t.start(mode='pop', kid=kid))
                self.assertTrue(second['completed'])
                self.assertEqual(second['popQuiz']['minutes'], 60)
                self.assertEqual(len(t.profile(kid)['popPasses']), 1)


class PopQuizTests(unittest.TestCase):
    def setUp(self):
        self.t = test_server.PracticeTests()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        deck = patch('pop_quiz.deck', side_effect=sample_deck)
        self.deck = deck.start()
        self.addCleanup(deck.stop)
        challenge = patch('pop_quiz.challenge_deck', side_effect=sample_deck)
        self.challenge_deck = challenge.start()
        self.addCleanup(challenge.stop)
        prep = patch('pop_quiz.practice_deck', side_effect=sample_practice)
        self.prep_deck = prep.start()
        self.addCleanup(prep.stop)
        self.t.now = OPEN
        self.mode()

    def mode(self, quiz_mode='guided'):
        self.t.site = server.Site(self.t.site.path.parent, quiz_mode=quiz_mode)

    def start(self, kid='fox', **options):
        return self.t.start('math', 'pop', kid, **options)

    def status(self, kid='fox'):
        return self.t.profile(kid)['popQuiz']

    def practice(self, kid='fox'):
        # Launch from an unrelated tab. A client cannot change the size or add a timer.
        return self.t.start('chess', 'prep', kid, count=25, seconds=60)

    def use(self, token, kid='fox', day=DAY):
        return self.t.post('parent/pop-quiz/use', token, kid=kid, date=day)

    def test_local_date_and_incomplete_quiz_at_midnight(self):
        self.t.now = OPEN - 1
        self.assertEqual(self.status()['state'], 'open')
        self.assertEqual(self.status()['endsAt'], OPEN)
        self.t.now = OPEN
        status = self.status()
        self.assertEqual((status['date'], status['state'], status['count'],
                          status['pass'], status['minutes']), (DAY, 'open', 25, 20, 60))
        self.assertEqual(status['maxAttempts'], 3)
        self.assertFalse(status['practiceRequired'])
        active = self.start(count=1, seconds=60, **{'pass': 1})
        self.assertEqual(active['count'], 25)
        self.assertIsNone(active['seconds'])
        self.assertNotIn('answer', active['question'])
        for _ in range(24):
            active = self.t.answer(active)['round']
        with self.assertRaises(server.Problem):
            self.t.post('finish', id=active['id'])
        self.t.now = CLOSE - 1
        self.assertEqual(self.t.profile()['active'], active)
        self.assertEqual(self.start()['id'], active['id'])
        self.t.now = CLOSE
        # The browser can still be displaying question 25 at midnight.
        with self.assertRaises(server.Problem) as error:
            self.t.post('answer', id=active['id'], index=24, answer='fj fj fj fj')
        self.assertEqual(error.exception.status, 409)
        self.assertIsNone(self.t.profile()['active'])
        self.assertEqual(self.status()['state'], 'open')
        self.assertEqual(self.status()['date'], CHALLENGE_DAY)
        self.assertIsNone(self.status()['earnedAt'])
        self.assertEqual(self.t.start()['mode'], 'level')

    def test_retry_and_equal_weight_preserve_wallet_stars_goal_and_checkpoint(self):
        for _ in range(server.CHECKPOINT_INTERVAL - 1):
            self.t.play(self.t.start())
        before = self.t.profile()
        failed = self.t.play(self.start(**{'pass': 1}), errors=6)
        self.assertFalse(failed['completed'])
        self.assertEqual((failed['accuracy'], failed['points']), (76, 0))
        self.assertEqual(self.status()['state'], 'cooldown')
        self.assertEqual(self.status()['best'], 19)
        self.assertIsNone(self.status()['earnedAt'])
        with self.assertRaises(server.Problem):
            self.use(self.t.login())
        self.t.now += WAIT
        self.assertEqual(self.status()['state'], 'practice')
        self.t.play(self.practice())
        # Correcting typing mistakes still earns one correct response.
        passed = self.t.play(self.start(), errors=5, mistakes=5)
        self.assertTrue(passed['completed'])
        self.assertEqual((passed['accuracy'], passed['points']), (80, 0))
        after = self.t.profile()
        self.assertEqual(passed['popQuiz'], after['popQuiz'])
        self.assertEqual((after['popQuiz']['attempts'], after['popQuiz']['best']), (2, 20))
        self.assertEqual(after['popQuiz']['state'], 'earned')
        for field in ('points', 'earned', 'walletVersion', 'redemptions', 'rewards', 'family', 'checkpoint'):
            self.assertEqual(after[field], before[field], field)
        for subject in server.tracks('fox'):
            self.assertEqual(after[subject]['levels'], before[subject]['levels'])

    def test_retry_clock_is_per_child_and_restarts_after_each_failure(self):
        self.t.now += 0.25  # Fractional timestamps must not shorten the wait.
        first = self.start()
        failed = self.t.play(first, errors=6)
        retry = self.t.now + WAIT
        self.assertEqual(failed['popQuiz'], self.status())
        self.assertEqual(self.status()['retryAt'], retry)
        self.assertEqual(self.status()['refreshIn'], WAIT)
        self.assertTrue(self.status()['practiceRequired'])
        self.t.play(self.practice())
        self.assertFalse(self.status()['practiceRequired'])
        self.assertEqual(self.status('bear')['state'], 'open')
        self.t.play(self.start('bear'))
        self.mode()
        self.t.now = retry - 0.1
        self.assertEqual(self.status()['state'], 'cooldown')
        self.assertEqual(self.status()['refreshIn'], 1)
        with self.assertRaises(server.Problem) as error:
            self.t.start('typing', 'pop', 'fox', retryAt=0)
        self.assertEqual(error.exception.status, 409)
        self.assertEqual(self.deck.call_count, 2)
        # A browser retransmitting a final answer must not reset the timer.
        self.t.post('answer', id=first['id'], index=24, answer='fj fj fj fj')
        self.assertEqual(self.status()['retryAt'], retry)
        self.t.now = retry
        self.assertEqual(self.status()['state'], 'open')
        again = self.start()
        self.assertNotEqual(again['id'], first['id'])
        self.t.play(again, errors=9)
        status = self.status()
        self.assertEqual((status['state'], status['retryAt']), ('cooldown', self.t.now + WAIT))
        self.assertEqual((status['attempts'], status['best']), (2, 19))
        self.assertTrue(status['practiceRequired'])
        self.assertEqual(status['practiceCount'], 15)
        self.assertEqual(self.status('bear')['state'], 'earned')
        with self.assertRaises(server.Problem):
            self.start()

    def test_practice_before_and_between_tries_does_not_spend_a_try_or_award_anything(self):
        for _ in range(server.CHECKPOINT_INTERVAL - 1):
            self.t.play(self.t.start())
        before = self.t.profile()
        warmup = self.practice()
        self.assertEqual((warmup['mode'], warmup['count'], warmup['seconds']), ('prep', 10, None))
        self.assertNotIn('answer', warmup['question'])
        self.assertEqual(self.prep_deck.call_args.args[1:], ('fox', OPEN, 10))
        resumed = self.t.answer(warmup)['round']
        self.assertEqual(self.practice(), resumed)
        self.assertEqual(self.t.profile()['active'], resumed)
        result = self.t.play(resumed)
        self.assertEqual((result['correct'], result['points']), (10, 0))
        self.assertIsNone(result['practiceFocus'])
        self.assertEqual(result['popQuiz'], self.status())
        self.assertEqual((self.status()['state'], self.status()['attempts']), ('open', 0))
        self.assertIsNone(self.status()['best'])
        self.assertIsNone(self.status()['earnedAt'])
        self.t.play(self.start(), errors=6)
        retry = self.t.now + WAIT
        self.assertTrue(self.status()['practiceRequired'])
        for errors in (9, 0):
            result = self.t.play(self.practice(), errors=errors)
            self.assertEqual(result['practiceFocus'], 'One more' if errors else None)
            status = self.status()
            self.assertEqual(result['popQuiz'], status)
            self.assertFalse(status['practiceRequired'])
            self.assertEqual(result['points'], 0)
            self.assertEqual((status['state'], status['retryAt']), ('cooldown', retry))
            self.assertEqual((status['attempts'], status['best'], status['earnedAt']), (1, 19, None))
        after = self.t.profile()
        for key in ('points', 'earned', 'walletVersion', 'family', 'checkpoint', 'typingDue'):
            self.assertEqual(after[key], before[key], key)
        for subject in server.tracks('fox'):
            self.assertEqual(after[subject]['levels'], before[subject]['levels'])
        # Practice started during the wait can finish after the clock opens.
        self.t.now = retry - 5
        finished = self.t.play(self.practice())
        self.assertEqual(finished['popQuiz']['state'], 'open')
        self.assertEqual(finished['popQuiz']['attempts'], 1)
        self.t.play(self.start())
        with self.assertRaises(server.Problem):
            self.practice()

    def test_only_a_full_personal_practice_after_the_miss_unlocks_a_retry(self):
        self.t.play(self.practice())  # Optional warm-up.
        self.t.play(self.start(), errors=6)
        self.t.play(self.start('bear'), errors=6)
        self.t.play(self.practice('bear'))
        partial = self.practice()
        for _ in range(9):
            partial = self.t.answer(partial)['round']
        with self.assertRaises(server.Problem):
            self.t.post('finish', id=partial['id'])
        self.t.post('quit', id=partial['id'])
        self.t.play(self.t.start())  # A regular lesson cannot substitute either.
        self.t.now += WAIT
        self.mode()
        self.assertEqual(self.status('bear')['state'], 'open')
        self.assertEqual(self.status()['state'], 'practice')
        self.assertTrue(self.status()['practiceRequired'])
        self.assertIsNone(self.status()['retryAt'])
        with self.assertRaises(server.Problem) as error:
            self.start(practiceRequired=False, attempts=0)
        self.assertEqual(error.exception.status, 409)
        self.assertEqual(self.deck.call_count, 2)
        # Completing practice is enough, even if the child misses every question.
        finished = self.t.play(self.practice(), errors=10)
        self.assertEqual((finished['correct'], finished['points']), (0, 0))
        self.assertEqual(finished['popQuiz'], self.status())
        self.assertEqual(self.status()['state'], 'open')
        self.assertFalse(self.status()['practiceRequired'])
        self.assertEqual(self.start()['count'], 25)

    def test_third_attempt_requires_longer_practice_and_grants_one_pass(self):
        before = self.t.profile()
        self.t.play(self.start(), errors=8)
        first_practice = self.practice()
        self.t.play(first_practice)
        self.t.now += WAIT
        self.t.play(self.start(), errors=6)
        retry = self.t.now + WAIT
        # Replaying the old practice receipt must not satisfy this requirement.
        self.t.post('finish', id=first_practice['id'])
        self.t.now = retry
        self.assertEqual(self.status()['state'], 'practice')
        with self.assertRaises(server.Problem):
            self.start()
        final_practice = self.practice()
        self.assertEqual(final_practice['count'], 15)
        self.assertEqual(self.prep_deck.call_args.args[1:], ('fox', OPEN, 15))
        for _ in range(10):
            final_practice = self.t.answer(final_practice)['round']
        self.assertTrue(self.status()['practiceRequired'])
        self.mode()
        self.assertEqual(self.practice(), final_practice)
        result = self.t.play(final_practice)
        self.assertEqual((result['total'], result['points']), (15, 0))
        self.assertEqual(result['popQuiz'], self.status())
        self.assertEqual(self.status()['state'], 'open')
        third = self.start()
        passed = self.t.play(third, errors=5)
        self.assertEqual(self.t.post('finish', id=third['id']), passed)
        after = self.t.profile()
        q = after['popQuiz']
        self.assertEqual((q['state'], q['attempts'], q['best']), ('earned', 3, 20))
        self.assertFalse(q['practiceRequired'])
        for field in ('points', 'earned', 'walletVersion', 'family', 'checkpoint', 'typingDue'):
            self.assertEqual(after[field], before[field])
        with self.assertRaises(server.Problem):
            self.start()
        token = self.t.login()
        self.use(token)
        with self.assertRaises(server.Problem):
            self.use(token)

    def test_switching_lessons_cannot_erase_mistakes_or_start_a_fresh_quiz(self):
        quiz = self.start()
        for _ in range(6):
            quiz = self.t.answer(quiz, wrong=True)['round']
        self.t.post('quit', id=quiz['id'])
        self.assertIsNone(self.t.profile()['active'])
        self.assertTrue(self.status()['paused'])
        self.assertEqual(self.status()['attempts'], 0)
        self.t.play(self.t.start())
        self.mode()
        restored = self.start()
        self.assertEqual(restored, quiz)
        self.assertFalse(self.status()['paused'])
        self.deck.assert_called_once()
        failed = self.t.play(restored)
        self.assertEqual((failed['correct'], failed['popQuiz']['state']), (19, 'cooldown'))
        self.assertEqual(self.status()['retryAt'], self.t.now + WAIT)

    def test_three_misses_close_quiz_even_with_time_left_this_week(self):
        for expected in (10, 15):
            failed = self.t.play(self.start(), errors=6)
            self.assertEqual(failed['popQuiz']['practiceCount'], expected)
            self.t.play(self.practice())
            self.t.now = failed['popQuiz']['retryAt']
        final = self.start()
        failed = self.t.play(final, errors=6)
        self.assertEqual(self.t.post('finish', id=final['id']), failed)
        self.t.now += WAIT
        self.assertLess(self.t.now, CLOSE)
        self.assertEqual(self.status()['state'], 'closed')
        self.assertEqual(self.status()['attempts'], 3)
        with self.assertRaises(server.Problem):
            self.start()
        self.assertEqual(self.deck.call_count, 3)
        self.assertEqual(self.status('bear')['state'], 'open')

    def test_late_miss_cannot_carry_cooldown_to_next_week(self):
        self.t.now = CLOSE - WAIT - 50  # 25 submissions at two seconds each
        self.t.play(self.start('bear'), errors=6)
        self.assertEqual(self.status('bear')['state'], 'closed')
        self.t.now = CLOSE
        q = self.status('bear')
        self.assertEqual((q['date'], q['state'], q['attempts']), (CHALLENGE_DAY, 'open', 0))
        self.assertFalse(q['practiceRequired'])
        self.t.play(self.start('bear'))
        self.assertEqual([p['date'] for p in self.t.profile('bear')['popPasses']], [CHALLENGE_DAY])

    def test_overnight_practice_and_retry_within_week(self):
        midnight = datetime(2024, 1, 2).timestamp()
        self.t.now = midnight - 60
        self.t.play(self.start(), errors=6)
        retry = self.status()['retryAt']
        self.t.now = midnight + 1
        self.assertTrue(self.status()['practiceRequired'])
        self.t.play(self.practice())
        self.t.now = retry
        self.t.play(self.start())
        self.assertEqual((self.status()['state'], self.status()['date']), ('earned', DAY))

    def test_off_mode_hides_quiz_and_preserves_earned_pass(self):
        self.t.play(self.start())
        active = self.start('bear')
        self.mode('off')
        self.assertIsNone(self.status())
        self.assertIsNone(self.t.profile('bear')['active'])
        with self.assertRaises(server.Problem):
            self.start('bear')
        with self.assertRaises(server.Problem):
            self.practice('bear')
        with self.assertRaises(server.Problem):
            self.t.post('answer', id=active['id'], index=0, answer='1')
        self.use(self.t.login())
        self.assertTrue(self.t.profile()['popPasses'][0]['usedAt'])

    def test_unfinished_practice_expires_at_week_boundary(self):
        self.t.now = CLOSE - 1
        self.practice()
        self.t.now = CLOSE
        self.assertIsNone(self.t.profile()['active'])
        self.assertEqual(self.status()['attempts'], 0)

    def test_single_award_per_child_and_parent_only_use_after_restart(self):
        active = self.start()
        for _ in range(24):
            active = self.t.answer(active)['round']

        def submit(_):
            return self.t.post('answer', id=active['id'], index=24, answer='fj fj fj fj')['result']

        self.t.now = CLOSE - 120
        with ThreadPoolExecutor(max_workers=2) as pool:
            first, duplicate = pool.map(submit, range(2))
        self.assertEqual(first, duplicate)
        self.assertEqual(first, self.t.post('finish', id=active['id']))
        self.assertEqual(self.status()['attempts'], 1)
        self.assertEqual(self.status('bear')['state'], 'open')
        with self.assertRaises(server.Problem):
            self.start()
        self.t.play(self.start('bear'))
        self.t.now = CLOSE - 30
        self.mode()
        for kid in server.KIDS:
            self.assertEqual(self.status(kid)['state'], 'earned')
            self.assertEqual(self.t.profile(kid)['points'], 0)
        with self.assertRaises(server.Problem) as error:
            self.use(None)
        self.assertEqual(error.exception.status, 401)
        token = self.t.login()
        with self.assertRaises(server.Problem):
            self.use(token, day='2024-01-04')
        dashboard = self.use(token)
        for child in dashboard['kids']:
            self.assertEqual(child['popQuiz'], self.status(child['kid']))
        self.assertEqual(self.status()['state'], 'used')
        self.assertEqual(self.status('bear')['state'], 'earned')
        used = self.status()['usedAt']
        self.t.now += 10
        with self.assertRaises(server.Problem):
            self.use(token)
        self.assertEqual(self.status()['usedAt'], used)
        self.use(token, 'bear')
        self.mode()
        for kid in server.KIDS:
            self.assertEqual(self.status(kid)['state'], 'used')
            self.assertEqual(self.t.profile(kid)['walletVersion'], 0)

    def test_challenge_uses_new_decks_until_22_correct_without_waiting(self):
        def numbered_deck(db, kid, cutoff):
            questions = sample_deck(db, kid, cutoff)
            n = 100 + self.challenge_deck.call_count
            questions[0].update(prompt=f'{n} + 1', answer=str(n + 1))
            return questions

        self.challenge_deck.side_effect = numbered_deck
        self.mode('challenge')
        self.t.now = CHALLENGE_OPEN
        before = self.t.profile()
        q = before['popQuiz']
        self.assertEqual(q['minPercent'], 85)
        self.assertEqual((q['date'], q['state'], q['count'], q['pass'], q['minutes']),
                         (CHALLENGE_DAY, 'open', 25, 22, 60))
        for attempt in range(1, 5):
            active = self.start(count=1, seconds=60, **{'pass': 20})
            self.assertEqual(active['count'], 25)
            self.assertIsNone(active['seconds'])
            self.assertEqual(self.start(), active)
            self.assertEqual(self.challenge_deck.call_count, attempt)
            self.assertEqual(active['question']['prompt'], f'{100 + attempt} + 1')
            failed = self.t.play(active, errors=4)
            self.assertEqual((failed['correct'], failed['accuracy'], failed['completed']), (21, 84, False))
            q = failed['popQuiz']
            self.assertEqual(q, self.status())
            self.assertEqual((q['state'], q['attempts'], q['best']), ('open', attempt, 21))
            self.assertIsNone(q['retryAt'])
            self.assertIsNone(q['maxAttempts'])
            self.assertFalse(q['practiceRequired'])
            self.assertFalse(self.t.profile()['popPasses'])
        self.prep_deck.assert_not_called()
        self.deck.assert_not_called()
        final = self.start()
        passed = self.t.play(final, errors=3)
        self.assertEqual(self.challenge_deck.call_count, 5)
        self.assertEqual((passed['correct'], passed['accuracy'], passed['completed']), (22, 88, True))
        self.assertEqual(self.t.post('finish', id=final['id']), passed)
        after = self.t.profile()
        self.assertEqual(len(after['popPasses']), 1)
        self.assertEqual(after['popQuiz'], passed['popQuiz'])
        self.assertEqual((after['popQuiz']['state'], after['popQuiz']['attempts']), ('earned', 5))
        self.assertEqual(self.status('bear')['attempts'], 0)
        for field in ('points', 'earned', 'walletVersion', 'family', 'checkpoint', 'typingDue'):
            self.assertEqual(before[field], after[field], field)
        with self.assertRaises(server.Problem):
            self.start()

    def test_challenge_preserves_separate_passes_per_date_and_player(self):
        for kid in server.KIDS:
            self.t.play(self.start(kid), errors=5)
        self.mode('challenge')
        self.t.now = CHALLENGE_OPEN
        for kid in server.KIDS:
            self.assertEqual(self.status(kid)['state'], 'open')
            self.assertIsNone(self.status(kid)['best'])
            self.assertEqual([p['date'] for p in self.t.profile(kid)['popPasses']], [DAY])
            self.t.play(self.start(kid), errors=3)
        self.t.site = server.Site(self.t.site.path.parent)
        token = self.t.login()
        for kid, first, second in [('fox', DAY, CHALLENGE_DAY), ('bear', CHALLENGE_DAY, DAY)]:
            with self.assertRaises(server.Problem):
                self.use(None, kid, first)
            dashboard = self.use(token, kid, first)
            child = next(k for k in dashboard['kids'] if k['kid'] == kid)
            self.assertEqual(child['popPasses'], self.t.profile(kid)['popPasses'])
            passes = {p['date']: p for p in child['popPasses']}
            self.assertEqual(set(passes), {DAY, CHALLENGE_DAY})
            self.assertEqual([p['minutes'] for p in passes.values()], [60, 60])
            self.assertLess(passes[DAY]['earnedAt'], passes[CHALLENGE_DAY]['earnedAt'])
            self.assertIsNotNone(passes[first]['usedAt'])
            self.assertIsNone(passes[second]['usedAt'])
            self.assertEqual(self.status(kid)['state'], 'used' if first == CHALLENGE_DAY else 'earned')
            with self.assertRaises(server.Problem):
                self.use(token, kid, first)
            self.use(token, kid, second)
            self.assertEqual(self.status(kid)['state'], 'used')
            self.assertEqual(self.t.profile(kid)['walletVersion'], 0)
            with self.assertRaises(server.Problem):
                self.start(kid)

    def test_player_redeems_exact_pass_without_spending_points_or_resetting_quiz(self):
        self.t.play(self.t.start())
        self.t.play(self.start())
        self.mode('challenge')
        self.t.now = CHALLENGE_OPEN
        self.t.play(self.start(), errors=1)
        self.t.play(self.start('bear'))
        before = self.t.profile()
        sibling = self.t.profile('bear')['popPasses']
        passes = {p['date']: p for p in before['popPasses']}
        order = dict(kid='fox', date=CHALLENGE_DAY, earnedAt=passes[CHALLENGE_DAY]['earnedAt'])
        for changes in (dict(kid='bear'), dict(date=DAY), dict(date='2024-01-04'),
                        dict(earnedAt=order['earnedAt'] - 1), dict(earnedAt=None)):
            with self.subTest(changes=changes), self.assertRaises(server.Problem):
                self.t.post('pop-quiz/use', **dict(order, **changes))
        with self.assertRaises(server.Problem):
            self.t.post('pop-quiz/use', kid='fox', date=CHALLENGE_DAY)
        self.assertEqual(self.t.profile()['popPasses'], before['popPasses'])

        used = self.t.now
        result = self.t.post('pop-quiz/use', **order)
        receipt = result['receipt']
        self.assertEqual((receipt['kid'], receipt['date'], receipt['usedAt'], receipt['minutes']),
                         ('fox', CHALLENGE_DAY, used, 60))
        after = result['profile']
        self.assertEqual(after['popQuiz']['state'], 'used')
        self.assertEqual(after['popQuiz']['usedAt'], used)
        self.assertGreater(before['points'], 0)
        for field in ('points', 'earned', 'walletVersion', 'redemptions', 'family'):
            self.assertEqual(after[field], before[field], field)
        self.t.now += 10
        with self.assertRaises(server.Problem):
            self.t.post('pop-quiz/use', **order)
        with self.assertRaises(server.Problem):
            self.start()
        self.t.site = server.Site(self.t.site.path.parent)
        saved = {p['date']: p for p in self.t.profile()['popPasses']}
        self.assertEqual(saved[CHALLENGE_DAY]['usedAt'], used)
        self.assertEqual(saved[DAY], passes[DAY])
        self.t.post('pop-quiz/use', kid='fox', date=DAY, earnedAt=saved[DAY]['earnedAt'])
        self.assertEqual(self.status()['usedAt'], used)
        self.assertTrue(all(p['usedAt'] for p in self.t.profile()['popPasses']))
        self.assertEqual(self.t.profile('bear')['popPasses'], sibling)

    def test_player_and_parent_can_only_redeem_the_same_pass_once(self):
        self.mode('challenge')
        self.t.now = CHALLENGE_OPEN
        self.t.play(self.start('bear'))
        token = self.t.login()
        earned = self.status('bear')['earnedAt']
        with self.assertRaises(server.Problem) as error:
            self.use(None, 'bear', CHALLENGE_DAY)
        self.assertEqual(error.exception.status, 401)

        def redeem(parent):
            try:
                if parent:
                    self.use(token, 'bear', CHALLENGE_DAY)
                else:
                    self.t.post('pop-quiz/use', kid='bear', date=CHALLENGE_DAY, earnedAt=earned)
                return True
            except server.Problem as exc:
                self.assertEqual(exc.status, 409)
                return False

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(redeem, [True, False]), [True, False])
        self.assertEqual(self.status('bear')['state'], 'used')
        self.assertEqual(self.t.profile('bear')['walletVersion'], 0)

    def test_challenge_survives_midnight_and_optional_practice(self):
        self.mode('challenge')
        self.t.now = datetime(2024, 1, 8, 23, 0).timestamp()
        active = self.t.answer(self.start('bear'), wrong=True)['round']
        self.t.post('quit', id=active['id'])
        self.t.now = datetime(2024, 1, 9, 1, 0).timestamp()
        self.t.site = server.Site(self.t.site.path.parent)
        self.assertTrue(self.status('bear')['paused'])
        self.assertEqual(self.start('bear'), active)
        self.challenge_deck.assert_called_once()
        self.t.play(active, errors=4)
        self.assertEqual(self.status('bear')['state'], 'open')
        prep = self.t.play(self.practice('bear'))
        self.assertEqual((prep['points'], prep['popQuiz']['attempts']), (0, 1))
        self.assertFalse(self.t.profile('bear')['popPasses'])
        self.t.now = datetime(2024, 1, 14).timestamp()
        self.assertEqual(self.t.play(self.start('bear'), errors=3)['popQuiz']['date'], CHALLENGE_DAY)
        self.assertEqual(self.status('bear')['state'], 'earned')

    def test_expired_quiz_answer_cannot_earn_the_new_pass(self):
        active = self.start()
        for _ in range(24):
            active = self.t.answer(active)['round']
        self.mode('challenge')
        self.t.now = CHALLENGE_OPEN
        with self.assertRaises(server.Problem):
            self.t.post('answer', id=active['id'], index=24, answer='fj fj fj fj')
        self.assertFalse(self.t.profile()['popPasses'])
        self.assertEqual(self.status()['attempts'], 0)
        self.assertFalse(self.status()['paused'])
        self.assertNotEqual(self.start()['id'], active['id'])


if __name__ == '__main__':
    unittest.main()
