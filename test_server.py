"""Run with python3 -m unittest from the project directory."""

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from http.client import HTTPConnection
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

import server


class PracticeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.site = server.Site(Path(temp.name))
        self.pin = self.site.parents.path.read_text().strip()
        self.now = datetime(2024, 1, 1, 12).timestamp()
        clock = patch('server.time.time', side_effect=lambda: self.now)
        clock.start()
        self.addCleanup(clock.stop)

    def post(self, action, token=None, **data):
        return self.site.request('POST', '/api/' + action, data, token)[0]

    def login(self):
        return self.site.request('POST', '/api/parent/login', {'pin': self.pin})[1]

    def profile(self, kid='fox'):
        return self.site.request('GET', '/api/profile', {'kid': kid})[0]

    def start(self, subject='math', mode='level', kid='fox', **options):
        return self.post('start', kid=kid, subject=subject, mode=mode, **options)

    def questions(self, active):
        with server.transaction(self.site.path) as db:
            row = db.execute('SELECT questions FROM rounds WHERE id=?', (active['id'],)).fetchone()
        return json.loads(row[0])

    def answer(self, active, wrong=False, **data):
        answer = self.questions(active)[active['index']]['answer']
        self.now += 2
        return self.post('answer', id=active['id'], index=active['index'],
                         answer='99999' if wrong else answer, **data)

    def play(self, active, errors=0, **data):
        while active:
            reply = self.answer(active, active['index'] < errors, **data)
            active = reply['round']
        return reply['result']

    def test_advancement_retry_replay(self):
        with self.assertRaises(server.Problem):
            self.start(level=2)
        session = self.start()
        self.assertNotIn('answer', session['question'])
        self.assertEqual(session, self.start())
        with self.assertRaises(server.Problem):
            self.post('finish', id=session['id'])
        a = self.answer(session)
        self.assertEqual(a, self.answer(session, wrong=True))
        first = self.play(a['round'], errors=2)
        self.assertEqual(first['count'], 5)
        self.assertEqual(first['points'], 18)
        self.assertEqual(first['unlocked'], 2)
        self.assertEqual(first, self.post('finish', id=session['id']))
        replay = self.play(self.start(level=1))
        self.assertTrue(replay['replay'])
        self.assertEqual(replay['points'], 5)
        self.assertIsNone(replay['unlocked'])
        self.assertFalse(self.play(self.start(), errors=2)['completed'])
        p = self.profile()
        self.assertEqual(p['math']['current'], 2)
        self.assertTrue(p['math']['levels'][2]['locked'])
        self.assertEqual(p['math']['levels'][0]['best'], 100)
        self.assertEqual(p['points'], 29)
        self.assertEqual(p['today'], dict(correct=12, total=15, rounds=3))

    def test_older_level_replays_keep_stars_best_score_and_next_level(self):
        for kid in ('fox', 'bear'):
            for subject in ('math', 'typing'):
                with self.subTest(kid=kid, subject=subject):
                    balance = self.profile(kid)['points']
                    for level in range(1, 7):
                        first = self.play(self.start(subject, kid=kid, level=level))
                        self.assertFalse(first['replay'])
                        self.assertEqual((first['points'], first['unlocked']), (20, level + 1))

                    # Level 2 is well behind the latest star. A weaker replay
                    # must not erase its best score or restore the clear bonus.
                    active = self.start(subject, kid=kid, level=2)
                    self.assertEqual(active['question']['level'], 2)
                    if subject == 'math':
                        weak = self.play(active, errors=2)
                        self.assertEqual(weak['points'], 3)
                    else:
                        weak = self.play(active, mistakes=5)
                        self.assertEqual(weak['points'], 0)
                    self.assertTrue(weak['replay'])
                    self.assertFalse(weak['completed'])
                    self.assertIsNone(weak['unlocked'])
                    self.site = server.Site(self.site.path.parent)
                    track = self.profile(kid)[subject]
                    self.assertEqual(track['current'], 7)
                    self.assertEqual([x['id'] for x in track['levels'] if x['completed']], list(range(1, 7)))
                    self.assertEqual([x['id'] for x in track['levels'] if not x['locked']], list(range(1, 8)))
                    self.assertEqual(track['levels'][1]['best'], 100)
                    with self.assertRaises(server.Problem):
                        self.start(subject, kid=kid, level=8)

                    again = self.play(self.start(subject, kid=kid, level=2))
                    self.assertTrue(again['replay'])
                    self.assertEqual(again['points'], 5)
                    self.assertIsNone(again['unlocked'])
                    p = self.profile(kid)
                    self.assertEqual(p['points'], balance + 6 * 20 + weak['points'] + 5)
                    self.assertEqual(p[subject]['levels'][1]['plays'], 3)
                    self.assertEqual(p[subject]['current'], 7)
                    next_level = self.start(subject, kid=kid)
                    self.assertEqual(next_level['level'], 7)
                    self.post('quit', id=next_level['id'])

    def test_all_levels_stay_open_after_replaying_first_and_last(self):
        last = len(self.profile()['math']['levels'])
        for level in range(1, last + 1):
            result = self.play(self.start(level=level))
            self.assertEqual(result['points'], 20)
            self.assertEqual(result['unlocked'], level + 1 if level < last else None)
        # With no unplayed level left, Play defaults to the final starred level.
        for options in ({}, dict(level=1)):
            active = self.start(**options)
            self.assertEqual(active['level'], options.get('level', last))
            replay = self.play(active)
            self.assertTrue(replay['replay'])
            self.assertEqual(replay['points'], 5)
            self.assertIsNone(replay['unlocked'])
        p = self.profile()
        self.assertEqual(p['points'], 20 * last + 10)
        self.assertEqual(p['math']['current'], last)
        self.assertTrue(all(level['completed'] and not level['locked'] for level in p['math']['levels']))
        report = self.site.request('GET', '/api/parent', {}, self.login())[0]['kids'][0]
        self.assertEqual(report['math']['completed'], last)
        self.assertTrue(report['recent'][0]['replay'])
        self.assertEqual(report['recent'][0]['level'], 1)
        with self.assertRaises(server.Problem):
            self.start(level=last + 1)

    def test_bear_continues_from_previous_final_lessons(self):
        for subject, old_end in (('math', 39), ('typing', 30)):
            with self.subTest(subject=subject):
                track = server.curriculum.TRACKS[subject]
                with patch.dict(track, bear=track['bear'][:old_end]):
                    for level in range(1, old_end + 1):
                        result = self.play(self.start(subject, kid='bear', level=level))
                    self.assertIsNone(result['unlocked'])
                    before = self.profile('bear')
                self.site = server.Site(self.site.path.parent)
                after = self.profile('bear')
                self.assertEqual(before['points'], after['points'])
                self.assertEqual(before[subject]['levels'], after[subject]['levels'][:old_end])
                self.assertEqual(after[subject]['current'], old_end + 1)
                self.assertFalse(after[subject]['levels'][old_end]['locked'])
                with self.assertRaises(server.Problem):
                    self.start(subject, kid='bear', level=old_end + 2)
                replay = self.play(self.start(subject, kid='bear', level=old_end))
                self.assertTrue(replay['replay'])
                self.assertEqual(replay['points'], 5)
                new = self.start(subject, kid='bear')
                self.assertEqual(new['level'], old_end + 1)
                self.assertEqual(self.play(new)['unlocked'], old_end + 2)

    def test_resume_isolation_and_quit(self):
        a, b = self.start(), self.start(kid='bear')
        a = self.answer(a, wrong=True)['round']
        self.site = server.Site(self.site.path.parent)
        self.assertEqual(self.profile()['active'], a)
        self.assertEqual(self.profile('bear')['active'], b)
        with self.assertRaises(server.Problem):
            self.start('typing')
        self.post('quit', id=a['id'])
        self.assertIsNone(self.profile()['active'])
        self.assertEqual(self.profile()['points'], 0)
        self.assertEqual(self.play(b)['balance'], 20)
        with patch('server.curriculum.generate', wraps=server.curriculum.generate) as generator:
            self.play(self.start(mode='review'))
            history = generator.call_args.args[4]
            self.assertEqual(len(history), 1)
            self.assertFalse(history[0]['correct'])
        self.assertEqual(self.profile()['points'], 10)

    def test_typing_uses_keystroke_accuracy(self):
        failed = self.play(self.start('typing'), mistakes=6)
        self.assertFalse(failed['completed'])
        self.assertLess(failed['accuracy'], 80)
        self.assertEqual(failed['points'], 0)
        self.assertGreater(failed['wpm'], 0)
        profile = self.profile()
        self.assertEqual(profile['typing']['current'], 1)
        with patch('server.curriculum.generate', wraps=server.curriculum.generate) as generator:
            self.play(self.start('typing'))
            history = generator.call_args.args[4]
            self.assertEqual(history[0]['mistakes'], 6)
            self.assertFalse(history[0]['correct'])
        self.assertEqual(self.profile()['typing']['current'], 2)
        round_ = self.start('typing', kid='bear')
        r = self.post('answer', id=round_['id'], index=0, answer=round_['question']['prompt'].upper())
        self.assertTrue(r['correct'])

    def test_typing_plan_uses_distinct_days_and_complete_sets(self):
        def plan():
            return self.profile()['typing']['plan']
        self.assertEqual(plan(), dict(day=1, days=0, rounds=0))
        active = self.start('typing', 'timed')
        self.answer(active)
        self.post('finish', id=active['id'])
        self.assertEqual(plan()['days'], 0)
        self.play(self.start('typing'))
        self.play(self.start('typing', 'review'))
        self.assertEqual(plan(), dict(day=1, days=1, rounds=2))
        self.now += 86400 * 3
        self.assertEqual(plan(), dict(day=2, days=1, rounds=0))
        self.assertEqual(self.profile('bear')['typing']['plan']['days'], 0)
        self.play(self.start('typing', 'mix'))
        self.assertEqual(plan(), dict(day=2, days=2, rounds=1))
        self.assertEqual(self.post('parent/login', pin=self.pin)['kids'][0]['typing']['plan'], plan())

    def test_checkpoint_uses_saved_work_and_never_awards_credit(self):
        self.assertIsNone(self.profile('bear')['checkpoint'])
        for kid in server.KIDS:
            with self.assertRaises(server.Problem):
                self.start(kid=kid, mode='checkpoint', level=5)
        seen = set()
        for options in ({}, dict(level=1), dict(subject='typing'),
                        dict(mode='drill', level=1), dict(mode='flash', level=12)):
            q = self.start(**options)
            seen.update((item['kind'], item['prompt']) for item in self.questions(q))
            # The typing session counts toward the checkpoint despite low accuracy.
            result = self.play(q, mistakes=20 if q['subject'] == 'typing' else 0)
        self.assertEqual(result['checkpointDue'], 5)
        self.now += 86400  # Any practice credit from the checkpoint would show up today.
        before = self.profile()
        self.assertEqual(before['checkpoint'], dict(sessions=5, due=5, pending=1, nextAt=10))
        q = self.start('typing', mode='checkpoint', level=5)
        deck = self.questions(q)
        self.assertEqual(len(deck), 5)
        self.assertEqual({item['kind'] for item in deck}, {'math', 'typing'})
        next_q = self.answer(q)['round']
        self.site = server.Site(self.site.path.parent)
        self.assertEqual(self.profile()['active'], next_q)
        self.post('quit', id=q['id'])
        q = self.start(mode='checkpoint', level=5)
        self.assertEqual(self.questions(q), deck)
        for item in deck:
            self.assertEqual((q['mode'], q['subject']), ('checkpoint', item['kind']))
            self.assertEqual(q['question']['kind'], q['subject'])
            self.assertNotIn('answer', q['question'])
            self.assertIn((q['subject'], q['question']['prompt']), seen)
            reply = self.answer(q)
            self.assertTrue(reply['correct'])
            q = reply['round']
        self.assertIsNone(q)
        self.assertEqual((reply['result']['paid'], reply['result']['points']), (0, 0))
        after = self.profile()
        self.assertEqual(after['checkpoint'], dict(sessions=5, due=None, pending=0, nextAt=10))
        for key in ('points', 'earned', 'family', 'typingDue'):
            self.assertEqual(after[key], before[key])
        for subject in server.SUBJECTS:
            self.assertEqual(after[subject]['levels'], before[subject]['levels'])
        self.assertEqual(after['typing']['plan'], before['typing']['plan'])
        with self.assertRaises(server.Problem):
            self.start(mode='checkpoint', level=5)

    def test_pending_checkpoints_survive_more_practice_in_order(self):
        q = self.start()
        self.answer(q)
        self.post('quit', id=q['id'])
        for count in (4, 5):
            q = self.start(mode='timed')
            for _ in range(count):
                q = self.answer(q)['round']
            self.post('finish', id=q['id'])
        self.assertEqual(self.profile()['checkpoint']['sessions'], 1)
        for _ in range(4):
            self.play(self.start(mode='review'))
        for _ in range(5):
            self.play(self.start('typing', 'mix'))
        self.site = server.Site(self.site.path.parent)
        self.assertEqual(self.profile()['checkpoint'], dict(sessions=10, due=5, pending=2, nextAt=15))
        with self.assertRaises(server.Problem):
            self.start(mode='checkpoint', level=10)
        q = self.start(mode='checkpoint', level=5)
        self.assertEqual({item['kind'] for item in self.questions(q)}, {'math'})
        self.play(q)
        self.assertEqual(self.profile()['checkpoint'], dict(sessions=10, due=10, pending=1, nextAt=15))
        self.play(self.start(mode='checkpoint', level=10))
        self.assertEqual(self.profile()['checkpoint'], dict(sessions=10, due=None, pending=0, nextAt=15))

    def test_v1_upgrade_schedules_one_cumulative_checkpoint_then_resumes_at_fifteen(self):
        # The only typing work predates 232 math attempts, beyond the 200-item window.
        first = self.start('typing')
        old_words = {q['prompt'] for q in self.questions(first)}
        self.play(first)
        for _ in range(3):
            self.play(self.start(mode='drill', level=1, seconds=210))
        for _ in range(8):
            self.play(self.start())
        before = self.profile()
        # Reconstruct the old schema and receipts in the isolated test database.
        with server.transaction(self.site.path) as db:
            db.execute('DROP TABLE checkpoints')
            db.execute("UPDATE rounds SET result=json_remove(result,'$.checkpointDue','$.typingDue')")
            db.execute('PRAGMA user_version=1')

        pending = dict(sessions=12, due=10, pending=1, nextAt=15)
        for _ in range(2):
            self.site = server.Site(self.site.path.parent)
            p = self.profile()
            self.assertEqual(p['checkpoint'], pending)
            self.assertEqual((p['points'], p['rewards']), (before['points'], before['rewards']))
        q = self.start(mode='checkpoint', level=10)
        deck = self.questions(q)
        self.assertEqual({item['kind'] for item in deck}, {'math', 'typing'})
        self.assertTrue(old_words.intersection(item['prompt'] for item in deck if item['kind'] == 'typing'))
        self.play(q)
        self.site = server.Site(self.site.path.parent)
        self.assertEqual(self.profile()['checkpoint'], dict(sessions=12, due=None, pending=0, nextAt=15))
        for _ in range(3):
            result = self.play(self.start())
        self.assertEqual(result['checkpointDue'], 15)
        self.assertEqual(self.profile()['checkpoint'], dict(sessions=15, due=15, pending=1, nextAt=20))

    def test_v2_activity_credit_upgrade_preserves_prior_wallet_and_rounds(self):
        self.now = datetime(2024, 1, 8, 12).timestamp()
        self.play(self.start())
        self.play(self.start())
        self.post('redeem', **self.player_order())
        pending = self.start('typing', kid='bear')
        before = self.profile()
        yesterday = self.now - 86400
        with server.transaction(self.site.path) as db:
            db.execute('DROP VIEW wallet_entries')
            db.execute('DROP TABLE activity_credits')
            db.execute('PRAGMA user_version=2')
            db.executemany('INSERT INTO coach_runs(ticket,kid,area,lesson,clean,at) VALUES (?,?,?,?,?,?)', [
                ('a'*32, 'fox', 'times', '7x8', 0, yesterday),
                ('b'*32, 'fox', 'times', '7x8', 1, yesterday),
                ('c'*32, 'bear', 'fingers', 'home', 1, yesterday),
                ('d'*32, 'bear', 'stories', 'who', 1, yesterday),
            ])
            db.execute("INSERT INTO dictionary_cards VALUES ('fox',2,0,0)")
            db.executemany('INSERT INTO quest_chests VALUES (?, ?, ?, 1)', [
                ('bear', '2024-01-07', yesterday), ('fox', '2024-01-07', yesterday)])
        for _ in range(2):
            self.site = server.Site(self.site.path.parent)
            fox, bear = self.profile(), self.profile('bear')
            self.assertEqual(fox['points'], before['points'] + 29)
            self.assertEqual(fox['earned'], before['earned'] + 29)
            self.assertEqual(fox['redemptions'], before['redemptions'])
            self.assertEqual(fox['rounds'], before['rounds'])
            self.assertEqual(bear['points'], 30)
            self.assertEqual(bear['active']['id'], pending['id'])
            self.assertEqual(self.post('coach', kid='fox', area='times', lesson='7x8',
                                       clean=False, ticket='a'*32)['balance'], fox['points'])
            self.assertEqual(self.post('dictionary', kid='fox', lesson=2, step=0,
                                       independent=True)['points'], 0)
            report = self.post('parent/login', pin=self.pin)['kids'][0]
            self.assertEqual([d['points'] for d in report['daily'][-2:]], [27, before['earned']+2])
            self.assertEqual(report['weeklyCredits'], {'round': 40, 'times': 2, 'dictionary': 2, 'chest': 25})

    def test_review_and_flash_prioritize_repeated_misses_beyond_recent_history(self):
        def event(a, correct=True):
            q = dict(kind='math', flash=7, prompt=f'{a} × 7', answer=str(a * 7),
                     skill='Multiplying by 7', hint='Count groups of seven.')
            return dict(question=q, correct=correct, mistakes=0, missed={}, at=int(self.now))

        history = [event(a % 10) for a in range(210)]
        history.extend(event(a, False) for a in (11, 12, 11, 12))
        weak = {'11 × 7', '12 × 7'}
        # Choose only the earliest candidates for random slots. The two missed
        # facts can appear only if the priority mechanism reserves their places.
        with patch.object(server.random, 'sample', side_effect=lambda pool, n: pool[:n]), \
                patch.object(server.random, 'choice', side_effect=lambda pool: pool[0]):
            for quiz in (server.review_deck(history), server.flash_quiz(7, history),
                         server.flash_quiz(13, history)):
                self.assertTrue(weak.issubset(q['prompt'] for q in quiz))
            recovered = history[:10] + [event(11), event(11)] + history[10:]
            for quiz in (server.review_deck(recovered), server.flash_quiz(7, recovered)):
                self.assertNotIn('11 × 7', {q['prompt'] for q in quiz})

    def test_typing_reminder_needs_two_math_sessions_and_a_full_typing_reset(self):
        for kid in server.KIDS:
            with self.subTest(kid=kid):
                self.assertFalse(self.play(self.start(kid=kid))['typingDue'])
                self.assertTrue(self.play(self.start(kid=kid, mode='mix'), errors=5)['typingDue'])
                q = self.start('typing', 'timed', kid=kid)
                self.answer(q)
                self.assertTrue(self.post('finish', id=q['id'])['typingDue'])
                self.assertTrue(self.profile(kid)['typingDue'])
                self.assertFalse(self.play(self.start('typing', kid=kid), mistakes=20)['typingDue'])
                self.assertFalse(self.profile(kid)['typingDue'])
                self.assertFalse(self.play(self.start(kid=kid))['typingDue'])

    def test_flash_tables_are_unique_correct_and_independent_of_levels(self):
        for options in (dict(kid='bear', level=2), dict(subject='typing', level=1),
                        dict(level=-1), dict(level=14)):
            with self.assertRaises(server.Problem):
                self.start(mode='flash', **options)
        before = self.profile()['math']
        for level in (0, 12, 13):
            q = self.start(mode='flash', level=level)
            self.assertEqual(q['count'], 10)
            facts = set()
            for i in range(10):
                a, b = map(int, q['question']['prompt'].split(' × '))
                self.assertTrue(0 <= a <= 12 and 0 <= b <= 12)
                facts.add((a, b))
                reply = self.post('answer', id=q['id'], index=i, answer=str(a * b))
                q = reply['round']
            self.assertEqual(len(facts), 10)
            if level < 13:
                self.assertEqual({b for a, b in facts}, {level})
            else:
                self.assertGreater(len({b for a, b in facts}), 1)
            self.assertEqual(reply['result']['points'], 10)
            self.assertIsNone(reply['result']['unlocked'])
        self.assertEqual(self.profile()['math'], before)

    def test_expected_keys_for_profile_report_and_review(self):
        q = self.start('typing')
        target = q['question']['prompt']
        key = target[0]
        for bad in [{'not-a-key': 3}, {'🖐': 1}, {key: -1}, {key: True}, []]:
            with self.assertRaises(server.Problem):
                self.answer(q, missed=bad)
        self.answer(q, missed={key: 2})
        self.answer(q, missed={key: 99})  # retry cannot add more errors
        self.post('quit', id=q['id'])
        keys = self.profile()['typing']['keys']
        self.assertEqual(keys[key], dict(hits=target.count(key), misses=2))
        self.assertEqual(sum(x['hits'] for x in keys.values()), len(target))
        self.assertEqual(self.profile('bear')['typing']['keys'], {})
        report = self.site.request('GET', '/api/parent', {}, self.login())[0]
        self.assertEqual(report['kids'][0]['typing']['keys'], keys)
        with patch('server.curriculum.generate', wraps=server.curriculum.generate) as generator:
            self.start(subject='typing', mode='review')
            history = generator.call_args.args[4]
            self.assertEqual(history[0]['missed'], {key: 2})
            self.assertEqual(history[0]['mistakes'], 2)

    def test_bear_capital_drill_checks_case(self):
        q = self.start(subject='typing', mode='drill', level=4, kid='bear')
        target = q['question']['prompt']
        self.assertTrue(q['question']['caseSensitive'])
        self.assertNotEqual(target.lower(), target)
        r = self.post('answer', id=q['id'], index=0, answer=target.lower())
        self.assertFalse(r['correct'])

    def test_timer_settles_on_resume_or_late_submission(self):
        active = self.start(mode='timed')
        self.assertEqual(active['remaining'], 60)
        next_ = self.answer(active)['round']
        self.assertEqual(next_['remaining'], 58)
        self.now += 60
        late = self.answer(next_)['result']
        self.assertEqual(late['seconds'], 60)
        self.assertEqual(late['count'], 100)
        self.assertEqual(late['total'], 1)
        self.assertEqual(late['points'], 1)
        self.assertEqual(late, self.post('finish', id=active['id']))
        self.answer(self.start(mode='timed', seconds=120))
        self.now += 125
        p = self.profile()
        self.assertIsNone(p['active'])
        self.assertEqual(p['points'], 2)
        self.assertEqual(p['math']['current'], 1)
        self.assertEqual(p['math']['levels'][0]['plays'], 0)
        empty = self.start(mode='timed')
        self.now += 61
        self.assertEqual(self.profile()['rounds'], 2)
        receipt = self.post('finish', id=empty['id'])
        self.assertEqual(receipt['rounds'], 2)
        self.assertEqual(receipt['points'], 0)

    def test_bear_workbook_and_personal_review(self):
        self.assertEqual(len(self.profile('bear')['math']['drills']), 11)
        for n in range(1, 12):
            active = self.start(kid='bear', mode='drill', level=n)
            self.assertEqual(active['count'], 5)
            self.assertIsNone(active['seconds'])
            self.assertEqual(active['question']['visual']['type'], 'workbook')
            if n in (10, 11):
                self.assertEqual(active['question']['visual']['page'], n)
                self.assertNotIn('answer', active['question'])
                self.assertEqual(self.profile('bear')['active']['question'], active['question'])
            self.assertEqual(self.play(active)['points'], 10)
        self.assertIsNone(self.profile('bear')['checkpoint'])
        self.assertTrue(self.profile('bear')['typingDue'])
        self.assertEqual(self.profile('bear')['math']['current'], 1)
        self.assertEqual(self.profile()['rounds'], 0)
        self.assertEqual(self.play(self.start(kid='bear', mode='review'))['points'], 10)

    def test_drill_sheet_and_remainder(self):
        self.assertEqual(len(self.profile()['math']['drills']), 13)
        for options in [dict(kid='bear', level=1, seconds=210), dict(subject='typing', level=1, seconds=210), dict(level=14),
                        dict(level=3, seconds=210), dict(level=1, seconds=60)]:
            with self.assertRaises(server.Problem):
                self.start(mode='drill', **options)
        active = self.start(mode='drill', level=1, seconds=210)
        self.assertEqual(active['count'], 64)
        self.assertEqual(active['remaining'], 210)
        sheet = self.play(active)
        self.assertEqual(sheet['points'], 64)
        self.assertEqual(sheet['count'], 64)
        self.assertEqual(sheet['seconds'], 128)
        self.assertIsNone(sheet['unlocked'])
        short = self.start(mode='drill', level=2, seconds=210)
        self.answer(short)
        self.now += 210
        self.assertEqual(self.post('finish', id=short['id'])['count'], 64)
        recent = self.site.request('GET', '/api/parent', {}, self.login())[0]['kids'][0]['recent'][0]
        self.assertEqual((recent['count'], recent['total']), (64, 1))
        q = self.start(mode='drill', level=11)
        with self.assertRaises(server.Problem):
            self.post('answer', id=q['id'], index=0, answer='42')
        result = self.play(q)
        self.assertEqual(result['points'], 10)
        self.assertEqual(self.profile()['math']['current'], 1)
        self.assertEqual(self.profile()['math']['levels'][0]['plays'], 0)

    def test_parent_sessions_and_pin(self):
        with self.assertRaises(server.Problem):
            self.post('parent/reward', name='X', cost=1)
        self.assertEqual(self.site.parents.path.stat().st_mode & 0o777, 0o600)
        token, old = self.login(), self.login()
        new = '123456' if self.pin != '123456' else '654321'
        self.post('parent/pin', token, pin=new, current=self.pin)
        with self.assertRaises(server.Problem):
            self.login()
        with self.assertRaises(server.Problem):
            self.site.request('GET', '/api/parent', {}, old)
        self.post('parent/logout', token)
        with self.assertRaises(server.Problem):
            self.site.request('GET', '/api/parent', {}, token)
        self.site = server.Site(self.site.path.parent)
        self.pin = new
        token = self.login()
        with patch('server.time.monotonic', return_value=time.monotonic() + 901):
            with self.assertRaises(server.Problem):
                self.site.request('GET', '/api/parent', {}, token)

    def test_rate_limit_and_errors(self):
        for _ in range(6):
            with self.assertRaises(server.Problem):
                self.post('parent/login', pin='')
        with self.assertRaises(server.Problem) as err:
            self.login()
        self.assertEqual(err.exception.status, 429)
        with self.assertRaises(server.Problem):
            self.start(mode='timed', seconds=900)
        with self.assertRaises(server.Problem):
            self.start(kid='other')
        id_ = self.start()['id']
        with self.assertRaises(server.Problem):
            self.post('answer', id=id_, index=1, answer='1')
        with self.assertRaises(server.Problem):
            self.post('answer', id=id_, index=0, answer='not a number')
        self.assertEqual(self.profile()['active']['index'], 0)

    def test_family_goal_counts_matching_days_once_and_survives_spending(self):
        token = self.login()
        p = self.profile()
        self.assertEqual(p['family']['name'], 'Family adventure')
        self.assertEqual(p['family']['target'], 20)
        edit = dict(name='Water park', target=1)
        with self.assertRaises(server.Problem):
            self.post('parent/family', **edit)
        self.post('parent/family', token, **edit)
        self.play(self.start(), errors=1)
        self.play(self.start(level=1))
        self.play(self.start('typing'))
        self.play(self.start(kid='bear'))
        self.assertEqual(self.profile()['family']['days'], dict(fox=1, bear=0))
        for target in (18, 20, 1):
            self.post('parent/family', token, name=edit['name'], target=target)
            self.site = server.Site(self.site.path.parent)
            token = self.login()
            saved = self.profile('bear')['family']
            self.assertEqual(saved['target'], target)
            self.assertEqual(saved['days'], dict(fox=1, bear=0))
            self.assertFalse(saved['ready'])
        self.post('parent/redeem', token, kid='fox', points=43, **p['rewards'][0])
        self.now += 86400
        self.play(self.start('typing', kid='bear'))
        self.play(self.start(kid='bear'), errors=2)
        q = self.start(kid='bear', mode='timed')
        for _ in range(4):
            q = self.answer(q)['round']
        self.post('finish', id=q['id'])
        family = self.profile()['family']
        self.assertEqual(family['days'], dict(fox=1, bear=0))
        self.assertEqual(family['today']['bear'], dict(math=False, typing=True))
        self.assertFalse(family['ready'])
        with self.assertRaises(server.Problem):
            self.post('parent/family/redeem', token, **edit)
        q = self.start(kid='bear', mode='timed')
        for _ in range(5):
            q = self.answer(q)['round']
        self.now += 61
        self.assertTrue(self.profile()['family']['ready'])
        with self.assertRaises(server.Problem):
            self.post('parent/family/redeem', token, name='Old goal', target=1)
        done = self.post('parent/family/redeem', token, **edit)
        self.assertEqual(done['family']['redeemed'], int(self.now))
        self.assertEqual(done['kids'][0]['points'], 3)
        self.site = server.Site(self.site.path.parent)
        self.assertEqual(self.profile('bear')['family'], done['family'])
        for action in ('parent/family/redeem', 'parent/family'):
            with self.assertRaises(server.Problem):
                self.post(action, self.login(), **edit)

    def test_reward_prices_seed_once_and_stay_editable_for_both_players(self):
        defaults = json.loads((server.ROOT / 'reward-defaults.json').read_text(encoding='utf-8'))
        rewards = self.profile()['rewards']
        self.assertEqual([dict(name=r['name'], cost=r['cost']) for r in rewards],
                         sorted(defaults, key=lambda r: r['cost']))
        game = next(r for r in rewards if 'game time' in r['name'].lower())
        tv = next(r for r in rewards if r['name'] == 'TV/movie time · 30 minutes')
        self.assertNotEqual(tv['id'], game['id'])
        self.assertEqual(tv['cost'], game['cost'])
        self.assertIn(tv, self.profile('bear')['rewards'])
        changed = dict(game, cost=game['cost'] + 1)
        changed_tv = dict(tv, cost=tv['cost'] + 2)
        token = self.login()
        self.post('parent/reward', token, **changed)
        self.post('parent/reward', token, **changed_tv)
        self.site = server.Site(self.site.path.parent)
        for kid in server.KIDS:
            saved = self.profile(kid)['rewards']
            self.assertIn(changed, saved)
            self.assertIn(changed_tv, saved)

    def player_order(self, kid='fox'):
        p = self.profile(kid)
        self.assertIs(type(p['walletVersion']), int)
        return dict(kid=kid, points=p['points'], walletVersion=p['walletVersion'], **p['rewards'][0])

    def test_player_exact_purchase_is_private_durable_and_not_parent_access(self):
        goal = dict(name='Family day', target=1)
        self.post('parent/family', self.login(), **goal)
        for kid in server.KIDS:
            for subject in server.SUBJECTS:
                self.play(self.start(subject, kid=kid))
        family = self.profile()['family']
        self.assertTrue(family['ready'])
        order = self.player_order()
        for action, body in [('reward', dict(name='Free', cost=1)), ('remove', dict(id=order['id'])),
                             ('redeem', order), ('family', goal), ('family/redeem', goal)]:
            with self.assertRaises(server.Problem) as error:
                self.post('parent/' + action, **body)
            self.assertEqual(error.exception.status, 401)

        reply = self.post('redeem', **order)
        with server.transaction(self.site.path) as db:
            entry = db.execute("SELECT id FROM ledger WHERE kid='fox' AND delta=-40").fetchone()
        item = dict(id=entry['id'], name=order['name'], cost=40, at=int(self.now))
        self.assertEqual(reply['receipt'], dict(item, before=40, after=0))
        self.assertEqual(reply['profile'], self.profile())
        self.assertEqual(reply['profile']['redemptions'], [item])
        self.assertEqual(reply['profile']['family'], family)
        self.assertEqual(self.profile('bear')['points'], 40)
        self.assertEqual(self.profile('bear')['redemptions'], [])
        self.post('redeem', **self.player_order('bear'))
        self.post('parent/remove', self.login(), id=order['id'])
        self.site = server.Site(self.site.path.parent)
        p = self.profile()
        self.assertEqual((p['points'], p['earned'], p['redemptions']), (0, 40, [item]))
        self.assertEqual(p['walletVersion'], reply['profile']['walletVersion'])
        self.assertNotEqual(self.profile('bear')['redemptions'][0]['id'], item['id'])

    def test_player_race_and_retry_after_reearning_same_balance(self):
        game = next(r for r in self.profile()['rewards'] if 'game time' in r['name'].lower())
        self.post('parent/reward', self.login(), **dict(game, cost=20))
        for _ in range(2):
            self.play(self.start())
        order = self.player_order()
        # Enough for two purchases, but simultaneous clicks confirm only one.
        with ThreadPoolExecutor(max_workers=2) as pool:
            requests = [pool.submit(self.post, 'redeem', **order) for _ in range(2)]
            errors = [exc for exc in (f.exception() for f in requests) if exc]
        self.assertEqual(len(errors), 1)
        self.assertIsInstance(errors[0], server.Problem)
        self.assertEqual(self.profile()['points'], 20)
        self.play(self.start())
        fresh = self.player_order()
        self.assertEqual(fresh['points'], order['points'])
        self.assertNotEqual(fresh['walletVersion'], order['walletVersion'])
        with self.assertRaises(server.Problem):
            self.post('redeem', **order)
        self.assertEqual(len(self.profile()['redemptions']), 1)
        renewed = self.post('redeem', **fresh)
        history = renewed['profile']['redemptions']
        self.assertEqual((renewed['profile']['points'], len(history)), (20, 2))
        self.assertEqual(history[0]['id'], renewed['receipt']['id'])

    def test_player_cannot_overspend_or_redeem_stale_rewards(self):
        self.play(self.start())
        with self.assertRaises(server.Problem):
            self.post('redeem', **self.player_order())
        self.play(self.start())
        order = self.player_order()
        for key in order:
            with self.subTest(missing=key), self.assertRaises(server.Problem):
                self.post('redeem', **{k: v for k, v in order.items() if k != key})
        with self.assertRaises(server.Problem):
            self.post('redeem', **dict(order, points=80))
        token = self.login()
        for name, cost in [('New name', order['cost']), (order['name'], 30)]:
            self.post('parent/reward', token, id=order['id'], name=name, cost=cost)
            with self.assertRaises(server.Problem):
                self.post('redeem', **order)
        self.post('parent/remove', token, id=order['id'])
        with self.assertRaises(server.Problem):
            self.post('redeem', **order)
        self.assertEqual(self.profile()['points'], 40)
        self.assertEqual(self.profile()['redemptions'], [])

    def test_dashboard_atomic_redemption_and_history(self):
        token = self.login()
        self.play(self.start())
        report = self.post('parent/reward', token, name='Cocoa', cost=10)
        reward = report['rewards'][0]
        k = report['kids'][0]
        self.assertEqual(len(k['daily']), 7)
        self.assertEqual(k['daily'][-1]['points'], 20)
        self.assertEqual(k['skills'][0]['accuracy'], 100)
        self.assertEqual(k['recent'][0]['seconds'], 10)
        self.post('parent/reward', token, id=reward['id'], name='Cake', cost=10)
        with self.assertRaises(server.Problem):
            self.post('parent/redeem', token, kid='fox', points=20, **reward)
        reward['name'] = 'Cake'

        def spend():
            try:
                self.post('parent/redeem', token, kid='fox', points=20, **reward)
                return True
            except server.Problem:
                return False

        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(spend) for _ in range(2)]
            self.assertEqual(sum(f.result() for f in futures), 1)
        report = self.post('parent/remove', token, id=reward['id'])
        self.assertEqual(report['kids'][0]['points'], 10)
        self.assertEqual(report['kids'][0]['earned'], 20)
        self.assertEqual(report['redemptions'][0]['name'], 'Cake')
        self.assertNotIn(reward, self.profile()['rewards'])
        with self.assertRaises(server.Problem):
            self.post('parent/redeem', token, kid='fox', points=10, **self.profile()['rewards'][0])
        for r in report['rewards']:
            self.post('parent/remove', token, id=r['id'])
        self.site = server.Site(self.site.path.parent)
        self.assertEqual(self.profile()['rewards'], [])


class LocalTests(unittest.TestCase):
    def test_only_private_networks(self):
        for ip, lan in [('0.0.0.0', None), ('192.168.1.5', None), ('192.168.1.5', '0.0.0.0/0'),
                        ('192.168.1.5', '192.168.2.0/24'), ('203.0.113.8', '203.0.113.0/24')]:
            with self.assertRaises(ValueError):
                server.network(ip, lan)
        _, names = server.network('192.168.1.5', '192.168.1.0/24', 'Example.local')
        self.assertEqual(names, {'192.168.1.5', 'example.local'})

    def test_http_boundary(self):
        with tempfile.TemporaryDirectory() as tmp:
            site = server.Site(tmp)
            with server.Server(('127.0.0.1', 0), site) as http:
                worker = threading.Thread(target=http.serve_forever, args=(0.05,), daemon=True)
                worker.start()

                def request(method, path, headers=None, body=None):
                    conn = HTTPConnection('127.0.0.1', http.server_port, timeout=5)
                    try:
                        conn.request(method, path, body, headers or {})
                        response = conn.getresponse()
                        response.read()
                        return response
                    finally:
                        conn.close()

                try:
                    url = '/api/profile?kid=fox'
                    self.assertEqual(request('GET', url).status, 200)
                    self.assertEqual(request('GET', url, {'Host': 'other.local'}).status, 403)
                    self.assertEqual(request('POST', '/api/start', {'Origin': 'http://other.local'}).status, 403)
                    self.assertEqual(request('POST', '/api/start', body='{}').status, 415)
                    self.assertEqual(request('GET', '/%2e%2e/server.py').status, 404)
                    self.assertEqual(request('GET', '/api/parent').status, 401)
                    login = request('POST', '/api/parent/login', {'Content-Type': 'application/json'},
                                    json.dumps({'pin': site.parents.path.read_text().strip()}))
                    cookie = login.getheader('Set-Cookie')
                    self.assertIn('HttpOnly', cookie)
                    self.assertIn('SameSite=Strict', cookie)
                    self.assertEqual(request('GET', '/api/parent', {'Cookie': cookie.split(';')[0]}).status, 200)
                finally:
                    http.shutdown()
                    worker.join()


if __name__ == '__main__':
    unittest.main()
