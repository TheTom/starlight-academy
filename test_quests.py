"""Daily quests and chest awards on a temporary Starlight site."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import unittest
from unittest.mock import patch

import server
import test_first_moves
import test_pop_server
import test_server


DAY = '2024-01-01'
MIDNIGHT = datetime(2024, 1, 2).timestamp()


class QuestTests(unittest.TestCase):
    def setUp(self):
        self.t = test_server.PracticeTests()
        self.t.setUp()
        self.addCleanup(self.t.doCleanups)
        self.t.now = datetime(2024, 1, 1, 12).timestamp()

    def board(self, kid='fox'):
        return self.t.profile(kid)['quests']

    def clear_day(self, kid='fox'):
        for subject in ('math', 'typing', 'fractions' if kid == 'fox' else 'reading'):
            self.t.play(self.t.start(subject, kid=kid))

    def test_personal_goals_and_parent_progress(self):
        t = self.t
        for kid, extra in [('fox', 'fractions'), ('bear', 'reading')]:
            board = self.board(kid)
            self.assertEqual(board['date'], DAY)
            self.assertCountEqual([q['subject'] for q in board['tasks']], ['typing', 'math', extra])
            self.assertEqual(board['completed'], 0)
            self.assertEqual(board['chestPoints'], 25)
            self.assertIsNone(board['ready'])
        self.clear_day('bear')
        self.assertEqual(self.board()['completed'], 0)
        bear = self.board('bear')
        self.assertEqual((bear['completed'], bear['ready']), (3, DAY))
        self.assertTrue(all(q['done'] for q in bear['tasks']))
        with self.assertRaises(server.Problem) as error:
            t.post('quests/open', kid='fox', date=DAY)
        self.assertEqual(error.exception.status, 409)
        self.assertEqual(t.profile()['points'], 0)
        before = t.profile('bear')
        reply = t.post('quests/open', kid='bear', date=DAY)
        self.assertEqual(reply['newMedals'], [15])
        self.assertEqual(reply['points'], 25)
        self.assertEqual(reply['profile']['points'], before['points'] + 25)
        self.assertEqual(reply['profile']['earned'], before['earned'] + 25)
        self.assertEqual(self.board()['opened'], 0)
        dashboard = t.site.request('GET', '/api/parent', {}, t.login())[0]
        for child in dashboard['kids']:
            self.assertEqual(child['quests'], self.board(child['kid']))
            self.assertEqual(child['daily'][-1]['points'], child['earned'])

    def test_only_qualifying_finished_rounds_advance_tasks(self):
        t = self.t
        timed = t.start(mode='timed')
        for _ in range(4):
            timed = t.answer(timed)['round']
        t.post('finish', id=timed['id'])
        t.play(t.start('typing'), mistakes=6)
        self.assertEqual(self.board()['completed'], 0)
        pending = t.start()
        for _ in range(4):
            pending = t.answer(pending)['round']
        self.assertEqual(self.board()['completed'], 0)
        t.play(pending)
        t.play(t.start(level=1))
        t.play(t.start(level=1), errors=3)
        self.assertEqual(self.board()['completed'], 1)
        self.assertIsNone(self.board()['ready'])
        with self.assertRaises(server.Problem):
            t.post('quests/open', kid='fox', date=DAY, completed=3, ready=DAY)
        self.assertEqual(self.board()['opened'], 0)

    def test_mixed_quizzes_and_checkpoint_do_not_fill_daily_tasks(self):
        t = self.t
        t.now -= 86400
        for _ in range(server.CHECKPOINT_INTERVAL):
            t.play(t.start())
        t.now += 86400
        t.play(t.start(mode='checkpoint', level=server.CHECKPOINT_INTERVAL))
        with patch('pop_quiz.practice_deck', test_pop_server.sample_practice):
            t.play(t.start(mode='prep'))
        with patch('pop_quiz.challenge_deck', test_pop_server.sample_deck):
            t.play(t.start(mode='pop'))
        self.assertEqual(self.board()['completed'], 0)
        self.assertIsNone(self.board()['ready'])

    def test_bear_can_clear_story_and_solo_moves_at_beginner_level(self):
        t = self.t
        t.now = MIDNIGHT
        t.play(t.start('reading', 'drill', 'bear', level=1))
        self.assertEqual(self.board('bear')['completed'], 0)
        story = t.start('reading', kid='bear')
        for i, q in enumerate(t.questions(story)):
            answer = next(a for a in q['choices'] if a != q['answer']) if i < 2 else q['answer']
            story = t.post('answer', id=story['id'], index=i, answer=answer)['round']
        self.assertEqual(self.board('bear')['completed'], 1)
        t.play(t.start(kid='bear'))
        moves = test_first_moves.FirstMovesTests()
        moves.t = t
        first = moves.move(moves.play()['firstMoves'])
        self.assertIsNone(self.board('bear')['ready'])
        self.assertTrue(moves.move(first['firstMoves'])['finished'])
        self.assertEqual(self.board('bear')['ready'], '2024-01-02')

    def test_math_lesson_cannot_replace_table_quiz(self):
        t = self.t
        t.now = MIDNIGHT + 86400
        self.clear_day()
        self.assertEqual(self.board()['completed'], 2)
        t.play(t.start(mode='flash', level=3), errors=2)
        self.assertEqual(self.board()['ready'], '2024-01-03')

    def test_every_route_is_playable_and_titles_unlock_all_three_medals(self):
        t = self.t
        moves = test_first_moves.FirstMovesTests()
        moves.t = t
        for kid in ('fox', 'bear'):
            titles, headings = set(), set()
            for n in range(1, 11):
                t.now = MIDNIGHT + (n - 2) * 86400 + 3600
                board = self.board(kid)
                headings.add(board['heading'])
                self.assertEqual(board['completed'], 0)
                for count, task in enumerate(board['tasks'], 1):
                    if task['kind'] == 'moves':
                        first = moves.move(moves.play()['firstMoves'])
                        result = moves.move(first['firstMoves'])
                    elif task['kind'] == 'flash':
                        result = t.play(t.start('math', 'flash', kid, level=7))
                    else:
                        result = t.play(t.start(task['subject'], kid=kid, level=1))
                    self.assertEqual(result['questCompleted'], count)
                result = t.post('quests/open', kid=kid, date=board['date'])
                self.assertEqual(result['newMedals'], {1: [15], 5: [16], 10: [17]}.get(n, []))
                self.assertEqual(result['points'], 25)
                titles.add(result['profile']['quests']['title'])
            self.assertEqual(len(titles), 10)
            self.assertEqual(len(headings), 7)

    def test_unopened_chest_survives_midnight_and_restart(self):
        t = self.t
        self.clear_day()
        t.now = MIDNIGHT - 1
        before = self.board()
        lesson_points = t.profile()['earned']
        self.assertEqual(before['ready'], DAY)
        t.now = MIDNIGHT
        t.site = server.Site(t.site.path.parent)
        today = self.board()
        self.assertEqual((today['date'], today['completed'], today['ready']), ('2024-01-02', 0, DAY))
        self.assertNotEqual([q['goal'] for q in before['tasks']], [q['goal'] for q in today['tasks']])
        for day in (None, '', '2023-12-31', '2024-01-02', '2024-01-03'):
            with self.subTest(day=day), self.assertRaises(server.Problem):
                t.post('quests/open', kid='fox', date=day)
        reply = t.post('quests/open', kid='fox', date=DAY)
        after = reply['profile']['quests']
        self.assertEqual((after['opened'], after['completed'], after['ready']), (1, 0, None))
        self.assertEqual(reply['profile']['achievements'][15]['earnedAt'], t.now)
        t.site = server.Site(t.site.path.parent)
        self.assertEqual(self.board(), after)
        with self.assertRaises(server.Problem) as error:
            t.post('quests/open', kid='fox', date=DAY)
        self.assertEqual(error.exception.status, 409)
        report = t.post('parent/login', pin=t.pin)['kids'][0]
        self.assertEqual(report['earned'], lesson_points + 25)
        yesterday, today = report['daily'][-2:]
        self.assertEqual(yesterday['points'], lesson_points)
        self.assertEqual((today['points'], today['rounds']), (25, 0))

    def test_one_chest_across_devices_pays_exactly_once(self):
        t = self.t
        self.clear_day()
        before = t.profile()

        def claim(_):
            try:
                return t.post('quests/open', kid='fox', date=DAY)
            except server.Problem as error:
                return error.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            replies = list(pool.map(claim, range(2)))
        self.assertEqual(replies.count(409), 1)
        receipt = next(r for r in replies if isinstance(r, dict))
        self.assertEqual(receipt['newMedals'], [15])
        self.assertEqual(receipt['points'], 25)
        after = t.profile()
        self.assertEqual(receipt['profile'], after)
        self.assertIsNone(after['quests']['ready'])
        self.assertEqual(after['quests']['opened'], 1)
        self.assertTrue(after['quests']['title'])
        self.assertNotEqual(after['quests']['title'], before['quests']['title'])
        self.assertEqual(after['points'], before['points'] + 25)
        self.assertEqual(after['earned'], before['earned'] + 25)
        self.assertGreater(after['walletVersion'], before['walletVersion'])
        for field in ('redemptions', 'deductions', 'popPasses', 'checkpoint', 'family', 'rounds'):
            self.assertEqual(before[field], after[field], field)
        t.play(t.start())
        self.assertIsNone(self.board()['ready'])

    def test_saved_chests_open_oldest_first_and_titles_belong_to_one_child(self):
        t = self.t
        self.clear_day()
        t.now = MIDNIGHT
        for subject in ('math', 'chess', 'fractions'):
            t.play(t.start(subject))
        second = '2024-01-02'
        self.assertEqual(self.board()['waiting'], 2)
        original = t.profile()
        with self.assertRaises(server.Problem):
            t.post('quests/open', kid='fox', date=second)
        first = t.post('quests/open', kid='fox', date=DAY)['profile']['quests']
        self.assertEqual(first['ready'], second)
        with self.assertRaises(server.Problem):
            t.post('quests/title', kid='fox', date=second)
        second_title = t.post('quests/open', kid='fox', date=second)['profile']['quests']['title']
        self.assertNotEqual(first['title'], second_title)
        with self.assertRaises(server.Problem):
            t.post('quests/title', kid='bear', date=DAY)
        paid = t.profile()
        self.assertEqual(paid['points'], original['points'] + 50)
        reply = t.post('quests/title', kid='fox', date=DAY)
        self.assertEqual(reply['newMedals'], [])
        self.assertEqual(reply['points'], 0)
        for field in ('points', 'earned', 'walletVersion'):
            self.assertEqual(reply['profile'][field], paid[field])
        t.site = server.Site(t.site.path.parent)
        saved = self.board()
        self.assertEqual((saved['waiting'], saved['opened'], saved['title']), (0, 2, first['title']))
