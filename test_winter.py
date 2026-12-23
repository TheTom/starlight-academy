"""Winter achievement progress, local dates and independent unlock times."""
from datetime import datetime, timedelta
import unittest

import test_server
from winter import collection


def stamp(day, seconds=0):
    return (datetime(2024, 1, 1) + timedelta(days=day, seconds=seconds)).timestamp()


def played(day, subject='math', mode='level', *, level=1, seconds=0,
           total=5, accuracy=100, completed=True):
    return dict(at=stamp(day, seconds), subject=subject, mode=mode, level=level,
                total=total, correct=total if subject == 'typing' else total * accuracy // 100,
                accuracy=accuracy, completed=completed)


class WinterTests(unittest.TestCase):
    def test_profile_and_parent_see_same_medals_without_bonus_points(self):
        t = test_server.PracticeTests()
        t.setUp()
        self.addCleanup(t.doCleanups)
        first = t.start('math', kid='bear')
        result = t.play(first)
        self.assertEqual(result['newMedals'], [0, 1])
        self.assertEqual(result['points'], 20)
        self.assertEqual(t.post('finish', id=first['id']), result)
        self.assertNotIn('newMedals', t.play(t.start('math', kid='bear')))
        badges = t.profile('bear')['achievements']
        self.assertEqual(badges[14]['current'], 2)
        self.assertEqual(t.profile('fox')['achievements'][14]['current'], 0)
        self.assertTrue(badges[5]['today'])
        self.assertEqual(badges[6]['remaining'], ['typing'])
        self.assertEqual(badges[9]['remaining'], ['typing', 'reading', 'chess'])
        dashboard = t.site.request('GET', '/api/parent', {}, t.login())[0]
        self.assertEqual(dashboard['kids'][1]['achievements'], badges)
        t.now += 86400
        later = t.profile('bear')['achievements']
        self.assertFalse(later[5]['today'])
        self.assertEqual(later[5]['current'], 1)
        self.assertEqual(later[0]['earnedAt'], badges[0]['earnedAt'])

    def test_quizzes_off_allow_lesson_stars_instead(self):
        rows = [played(0, level=i) for i in (1, 1, 2, 3, 4)]
        self.assertEqual(collection('fox', rows, quiz_enabled=False)[3]['current'], 4)
        rows.append(played(1, level=5))
        medals = collection('fox', rows, quiz_enabled=False)
        self.assertEqual(medals[3]['earnedAt'], stamp(1))
        self.assertEqual(medals[14]['current'], 3)

    def test_short_rounds_and_reviews(self):
        rows = [played(0, mode='timed', total=4),
                played(0, mode='prep'), played(0, mode='checkpoint'),
                played(0, mode='pop', completed=False), played(0, 'chess', 'match')]
        medals = collection('fox', rows)
        self.assertEqual([b['id'] for b in medals], list(range(18)))
        for medal in medals:
            self.assertEqual(medal['current'], 0)
            self.assertIsNone(medal['earnedAt'])
        rows.extend([played(0, 'mixed', 'pop', total=25, accuracy=88),
                     played(1, accuracy=60, completed=False), played(2, 'typing', accuracy=99)])
        medals = collection('fox', rows, stamp(1))
        self.assertEqual([b['earnedAt'] for b in medals[:5]], [stamp(1), None, None, stamp(0), stamp(1)])
        self.assertEqual(medals[5]['current'], 2)
        self.assertEqual(medals[14]['current'], 3)

    def test_local_days_can_have_gaps_and_need_each_subject(self):
        rows = []
        for day in range(0, 14, 2):
            rows.extend([played(day, 'fractions', accuracy=80),
                         played(day, 'typing', seconds=86399, accuracy=80),
                         played(day, 'chess', 'review', accuracy=80)])
        rows.extend([played(0), played(0), played(1), played(2), played(4, accuracy=60)])
        medals = collection('fox', rows[::-1])
        self.assertEqual(medals[5]['current'], 7)
        self.assertEqual(medals[6]['earnedAt'], stamp(12, 86399))
        self.assertEqual(medals[7]['current'], 0)
        self.assertEqual(medals[8]['earnedAt'], stamp(8))
        self.assertEqual(medals[9]['current'], 2)
        self.assertEqual(medals[13]['current'], 0)
        self.assertEqual(collection('bear', rows)[6]['current'], 2)

    def test_gold_needs_distinct_tables_and_lessons(self):
        tables = [played(0, mode='flash', level=i, total=10) for i in (0, 1, 1, 13)]
        tables += [played(0, mode='flash', level=2, total=10, accuracy=90)]
        self.assertEqual(collection('fox', tables)[10]['current'], 1)
        rows = [played(0, level=i) for i in (34, 35, 35, 60)]
        rows += [played(0, mode='drill', level=37),
                 played(0, 'reading', 'drill'), played(0, 'reading', 'review'),
                 played(0, 'reading', level=2), played(1, 'reading', level=2)]
        medals = collection('bear', rows)
        self.assertEqual((medals[10]['current'], medals[11]['current']), (2, 1))

    def test_crown_timestamp_and_replays(self):
        for kid in ('bear', 'fox'):
            with self.subTest(kid=kid):
                extra = 'reading' if kid == 'bear' else 'fractions'
                rows = [played(0, 'mixed', 'pop', total=25, accuracy=88)]
                for day in range(14):
                    rows.extend([played(day, 'typing'), played(day, 'chess', 'review'),
                                 played(day, extra, level=day + 1), played(day)])
                if kid == 'bear':
                    rows.extend(played(0, level=n) for n in range(35, 60))
                else:
                    rows.extend(played(0, mode='flash', level=n, total=10) for n in range(1, 13))
                self.assertEqual(collection(kid, rows)[14]['current'], 13)
                chests = [dict(opened=stamp(d)) for d in range(6,16)]
                self.assertEqual(collection(kid, rows, stamp(0), chests=chests[:9])[14]['current'], 16)
                earned = collection(kid, rows, stamp(0), chests=chests)
                self.assertTrue(all(b['current'] == b['target'] for b in earned))
                self.assertEqual(earned[14]['earnedAt'], stamp(15))
                self.assertEqual([b['earnedAt'] for b in earned[15:]], [stamp(6),stamp(10),stamp(15)])
                rows.extend([played(14, accuracy=20), played(15, 'typing')])
                self.assertEqual(collection(kid, rows[::-1], stamp(0), chests=chests), earned)
                self.assertEqual(collection(kid, rows, stamp(16), chests=chests)[14]['earnedAt'], stamp(16))
