"""Starlight's local HTTP server. Run python3 server.py --help for LAN options."""

import argparse
from collections import Counter, deque
from contextlib import contextmanager
from datetime import date, timedelta
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import math
import mimetypes
import os
from pathlib import Path
import random
import re
import secrets
import sqlite3
import sys
import time
from urllib.parse import parse_qs, unquote, urlsplit

import chess_finish
import chess_lessons
import chess_match
import curriculum
import content
import first_moves
import fraction_math
import literacy
import pop_quiz
import quests
import reading
import winter

ROOT = Path(__file__).resolve().parent
PUBLIC = ROOT / 'public'
KIDS = ('fox', 'bear')
SUBJECTS = ('math', 'typing')
MODES = ('level', 'mix', 'review', 'timed', 'drill', 'flash', 'checkpoint', 'pop', 'prep')
POP_SIZE = pop_quiz.SIZE
QUIZ_PERCENT = {'challenge': 85, 'guided': 80}
QUIZ_OPTIONS = (*QUIZ_PERCENT, 'off')
POP_WAIT = 60 * 60
POP_TRIES = 3
QUIZ_MODES = ('pop', 'prep')
REVIEW_ONLY = ('checkpoint', *QUIZ_MODES)
ROUND_SIZE = 5
CHECKPOINT_INTERVAL = 5
FLASH_SIZE = 10
MIXED_TABLES = 13
DICTIONARY_LESSONS = 9
DICTIONARY_STEPS = 3
DICTIONARY_POINTS = 2
DICTIONARY_REPLAY_POINTS = 1
COACH_POINTS = {'times': 1, 'fingers': 5, 'stories': 0}
HOME_KEYS = ('bumps', 'left', 'right', 'home')
COACH_LESSONS = {
    'fox': {
        'fingers': HOME_KEYS + ('index', 'middle', 'ring', 'pinky', 'digits45', 'digits67',
                                'digits38', 'digits29', 'digits10', 'digits', 'products'),
        'times': tuple(f'{a}x{b}' for a in range(6, 13) for b in range(2, 13)),
    },
    'bear': {'fingers': HOME_KEYS, 'stories': ('who', 'what', 'color', 'where', 'clues', 'mix')},
}
TIMED_LIMIT = 100
SHEET_SIZE = 64
SHEET_SECONDS = 210
COOKIE = 'starlight_parent'
SESSION_SECONDS = 15 * 60
PRIVATE = tuple(map(ipaddress.ip_network, ('192.168.0.0/16', '10.0.0.0/8', '172.16.0.0/12')))

SCHEMA = """
CREATE TABLE IF NOT EXISTS rounds (
    id TEXT PRIMARY KEY, kid TEXT NOT NULL, subject TEXT NOT NULL,
    mode TEXT NOT NULL, level INTEGER NOT NULL, started REAL NOT NULL,
    duration INTEGER, questions TEXT NOT NULL, ended REAL, result TEXT
);
CREATE UNIQUE INDEX IF NOT EXISTS one_active ON rounds(kid) WHERE ended IS NULL;
CREATE TABLE IF NOT EXISTS checkpoints (
    kid TEXT NOT NULL, milestone INTEGER NOT NULL, questions TEXT,
    PRIMARY KEY(kid, milestone)
);
CREATE TABLE IF NOT EXISTS first_moves (
    kid TEXT PRIMARY KEY, progress TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS dictionary_cards (
    kid TEXT NOT NULL, lesson INTEGER NOT NULL, step INTEGER NOT NULL,
    independent INTEGER NOT NULL CHECK (independent IN (0,1)),
    PRIMARY KEY(kid, lesson, step)
);
CREATE TABLE IF NOT EXISTS coach_runs (
    id INTEGER PRIMARY KEY, ticket TEXT NOT NULL UNIQUE, kid TEXT NOT NULL,
    area TEXT NOT NULL, lesson TEXT NOT NULL, clean INTEGER NOT NULL CHECK(clean IN (0,1)),
    at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS coach_by_kid ON coach_runs(kid, area, lesson, id);
CREATE TABLE IF NOT EXISTS pop_passes (
    kid TEXT NOT NULL, day TEXT NOT NULL, round_id TEXT UNIQUE NOT NULL REFERENCES rounds(id),
    earned INTEGER NOT NULL, used INTEGER, PRIMARY KEY(kid, day)
);
CREATE INDEX IF NOT EXISTS by_kid ON rounds(kid, ended);
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY, round_id TEXT NOT NULL REFERENCES rounds(id),
    position INTEGER NOT NULL, at REAL NOT NULL, question TEXT NOT NULL,
    skill TEXT NOT NULL, correct INTEGER NOT NULL, mistakes INTEGER NOT NULL,
    hits INTEGER NOT NULL, tries INTEGER NOT NULL, ms INTEGER NOT NULL,
    UNIQUE (round_id, position)
);
CREATE TABLE IF NOT EXISTS typing_keys (
    attempt_id INTEGER NOT NULL REFERENCES attempts(id), expected TEXT NOT NULL,
    hits INTEGER NOT NULL, misses INTEGER NOT NULL,
    PRIMARY KEY (attempt_id, expected)
);
CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY, kid TEXT NOT NULL, at REAL NOT NULL, delta INTEGER NOT NULL,
    round_id TEXT UNIQUE REFERENCES rounds(id), reward TEXT,
    CHECK ((round_id IS NULL AND reward IS NOT NULL AND delta < 0)
        OR (round_id IS NOT NULL AND reward IS NULL AND delta > 0))
);
CREATE INDEX IF NOT EXISTS ledger_by_kid ON ledger(kid);
-- The original ledger requires a real round for every credit. Keep short
-- activities separate so they cannot advance levels, quests or checkpoints.
CREATE TABLE IF NOT EXISTS activity_credits (
    kid TEXT NOT NULL, area TEXT NOT NULL, source TEXT NOT NULL,
    at REAL NOT NULL, delta INTEGER NOT NULL CHECK (delta > 0),
    ticket TEXT UNIQUE, PRIMARY KEY(kid, area, source)
);
CREATE VIEW IF NOT EXISTS wallet_entries AS
    SELECT kid,at,delta,'round' AS area FROM ledger
    UNION ALL SELECT kid,at,delta,area FROM activity_credits;
CREATE TABLE IF NOT EXISTS sportsmanship_deductions (
    ledger_id INTEGER PRIMARY KEY REFERENCES ledger(id)
);
CREATE VIEW IF NOT EXISTS redeemed_rewards AS
    SELECT * FROM ledger WHERE reward IS NOT NULL
    AND id NOT IN (SELECT ledger_id FROM sportsmanship_deductions);
CREATE TABLE IF NOT EXISTS rewards (
    id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, cost INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS family_goal (
    id INTEGER PRIMARY KEY CHECK (id = 1), name TEXT NOT NULL,
    target INTEGER NOT NULL CHECK (target BETWEEN 1 AND 365), redeemed INTEGER
);
INSERT OR IGNORE INTO family_goal(id,name,target) VALUES (1,'Family adventure',20);
""" + chess_match.SCHEMA + chess_finish.SCHEMA + quests.SCHEMA


class Problem(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def require(condition, message='Please check your choices.', status=400):
    if not condition:
        raise Problem(message, status)


def validate_ticket(ticket):
    require(isinstance(ticket, str) and re.fullmatch('[0-9a-f]{32}', ticket))


def backfill_activity_points(db, now):
    """Credit earlier completions once in the same transaction as the upgrade."""
    for area, points in COACH_POINTS.items():
        if points:
            db.execute("""
                INSERT INTO activity_credits(kid,area,source,at,delta,ticket)
                SELECT kid,area,id,at,?,ticket FROM coach_runs WHERE area=?
                ON CONFLICT(kid,area,source) DO NOTHING""", (points, area))
    # Original cards have no date. Record the credit when it is issued.
    db.execute("""
        INSERT INTO activity_credits(kid,area,source,at,delta)
        SELECT kid,'dictionary',lesson||':'||step,?,? FROM dictionary_cards WHERE true
        ON CONFLICT(kid,area,source) DO NOTHING""", (now, DICTIONARY_POINTS))
    db.execute("""
        INSERT INTO activity_credits(kid,area,source,at,delta)
        SELECT kid,'chest',day,opened,? FROM quest_chests WHERE true
        ON CONFLICT(kid,area,source) DO NOTHING""", (quests.CHEST_POINTS,))


def number(value, low=1, high=2**31 - 1):
    require(type(value) is int and low <= value <= high, 'Please enter a valid number.')
    return value


def choice(value, options):
    require(value in options)
    return value


def reward_name(value):
    require(isinstance(value, str) and 1 <= len(value.strip()) <= 60 and value.isprintable(),
            'Enter a reward name up to 60 characters.')
    return value.strip()


def percent(good, total):
    # Round down so a score displayed as 80% always qualifies.
    return good * 100 // total if total else 0


def speed(hits, ms):
    return round(hits * 12000 / ms, 1) if ms else None


def new_medals(previous, earned):
    return [b['id'] for a, b in zip(previous, earned)
            if a['earnedAt'] is None and b['earnedAt'] is not None]


def sessions(finished):
    return [r for r in finished if r['mode'] not in REVIEW_ONLY and r['total'] >= ROUND_SIZE]


def extra_subject(kid):
    return 'reading' if kid == 'bear' else 'fractions'


def tracks(kid):
    # The child can practice more subjects than the daily goal requires.
    return (*SUBJECTS, extra_subject(kid), 'chess')


def lesson_list(kid, subject):
    if subject == 'chess':
        return chess_lessons.levels(kid)
    if subject == 'reading':
        return [dict(id=i, title=s['title'], skill=s['skill'], words=s['words'])
                for i, s in enumerate(reading.STORIES, 1)]
    if subject == 'fractions':
        return fraction_math.LESSONS
    return curriculum.levels(kid, subject)


def typing_due(full):
    core = [r['subject'] for r in full if r['subject'] in (*SUBJECTS, 'fractions')]
    return len(core) >= 2 and 'typing' not in core[:2]


def review_level(current, lessons):
    if not lessons:
        return current
    weak = curriculum.recurring(lessons)
    pool = weak[:4] or [e['question'] for e in lessons]
    return random.choice(pool)['level']


def extra_questions(subject, mode, level, history, count):
    if mode == 'drill':
        return literacy.questions(level, history, count)
    lessons = [e for e in history if 'drill' not in e['question']]
    if mode == 'review':
        level = review_level(level, lessons)
    generate = reading.questions if subject == 'reading' else fraction_math.questions
    return generate(level, lessons, count)


def flash_quiz(table, history):
    """Keep the selected table fixed and shuffle the other factor."""
    tables = range(13) if table == MIXED_TABLES else [table]
    facts = [(a, b) for b in tables for a in range(13)]
    by_prompt = {f'{a} × {b}': (a, b) for a, b in facts}
    weak = [by_prompt[q['prompt']] for q in curriculum.recurring(history) if q['prompt'] in by_prompt][:3]
    selected = weak + random.sample([p for p in facts if p not in weak], FLASH_SIZE - len(weak))
    random.shuffle(selected)
    cards = []
    for a, b in selected:
        hint = (f'Count {a} groups of {b}. Try counting by {b}s.'
                if a and b else 'Zero groups or an empty group gives you zero.')
        cards.append(dict(kind='math', flash=table, prompt=f'{a} × {b}', answer=str(a * b),
                          hint=hint, skill=f'Multiplying by {b}'))
    return cards


def review_deck(history):
    """Sample real completed work, saving two places for recurring mistakes."""
    pool = {}
    for event in history:
        q = event['question']
        pool.setdefault((q['kind'], curriculum._fact(q)), q)
    questions = list(pool.values())
    chosen = curriculum.recurring(history)[:2]
    # Even with two misses in one subject, three slots cover the other tracks.
    for subject in tracks('fox'):
        if len(chosen) == ROUND_SIZE:
            break
        options = [q for q in questions if q['kind'] == subject]
        if options and not any(q['kind'] == subject for q in chosen):
            chosen.append(random.choice(options))
    remaining = [q for q in questions if q not in chosen]
    chosen.extend(random.sample(remaining, min(len(remaining), ROUND_SIZE - len(chosen))))
    while len(chosen) < ROUND_SIZE:
        chosen.append(random.choice(questions))
    random.shuffle(chosen)
    return chosen


@contextmanager
def transaction(path):
    db = sqlite3.connect(path, timeout=10, isolation_level=None)
    db.row_factory = sqlite3.Row
    try:
        db.execute('PRAGMA foreign_keys = ON')
        # A retry or a simultaneous redemption always sees the prior transaction.
        db.execute('BEGIN IMMEDIATE')
        yield db
        db.execute('COMMIT')
    finally:
        db.close()  # Closing without COMMIT rolls back the entire operation.


class Practice:
    def __init__(self, db, now, *, quiz_mode='challenge'):
        self.db = db
        self.now = now
        # A week's quiz and its pass share the date of Monday in server time.
        today = date.fromtimestamp(now)
        self.quiz_day = today - timedelta(days=today.weekday())
        self.quiz_mode = quiz_mode
        self.quiz_pass = math.ceil(POP_SIZE * QUIZ_PERCENT.get(quiz_mode, 0) / 100)
        # A single profile or dashboard also derives family progress from these
        # receipts. Reuse them only within the current request's transaction.
        self._receipts = {}

    def balances(self, kid):
        return self.db.execute("""
            SELECT coalesce(sum(delta),0), coalesce(sum(max(delta,0)),0)
            FROM wallet_entries WHERE kid = ?""", (kid,)).fetchone()

    def credit(self, kid, area, source, points, ticket=None):
        self.db.execute("""
            INSERT INTO activity_credits(kid,area,source,at,delta,ticket)
            VALUES (?,?,?,?,?,?)""", (kid, area, source, self.now, points, ticket))

    def receipt(self, kid, points, **progress):
        balance, earned = self.balances(kid)
        return dict(points=points, balance=balance, earned=earned,
                    walletVersion=self.wallet_version(kid), **progress)

    def library(self, packs, kid):
        solved = {r[0] for r in self.db.execute(
            "SELECT source FROM activity_credits WHERE kid=? AND area='pack'", (kid,))}
        return content.library(packs, kid, solved)

    def pack_answer(self, packs, data):
        require(set(data) == {'kid', 'pack', 'lesson', 'card', 'answer'})
        kid = choice(data['kid'], KIDS)

        def find(rows, field):
            item = next((row for row in rows if row['id'] == data[field]), None)
            require(item is not None, 'This lesson changed. Please reopen the library.', 409)
            return item

        pack = find(content.available(packs, kid), 'pack')
        lesson = find(pack['lessons'], 'lesson')
        card = find(lesson['cards'], 'card')
        answer = choice(data['answer'], card['choices'])
        correct = answer == card['answer']
        points = 0
        if correct:
            # A card is its own receipt, including across devices and restarts.
            source = content.key(pack, lesson, card)
            saved = self.db.execute("""
                INSERT INTO activity_credits(kid,area,source,at,delta)
                VALUES (?,'pack',?,?,2) ON CONFLICT(kid,area,source) DO NOTHING""",
                (kid, source, self.now))
            points = 2 * saved.rowcount
        return self.receipt(kid, points, correct=correct, explain=card['explain'])

    def rewards(self):
        return [dict(r) for r in self.db.execute('SELECT * FROM rewards ORDER BY cost, id')]

    def pop_passes(self, kid):
        return [dict(date=day, earnedAt=earned, usedAt=used, minutes=60)
                for day, earned, used in self.db.execute("""
                    SELECT day,earned,used FROM pop_passes WHERE kid=? ORDER BY day DESC""", (kid,))]

    def achievements(self, kid, rounds):
        review = self.db.execute('SELECT completed_at FROM chess_finishing WHERE kid=?', (kid,)).fetchone()
        return winter.collection(kid, rounds, review[0] if review else None,
                                 date.fromtimestamp(self.now), self.chests(kid),
                                 quiz_enabled=self.quiz_mode != 'off')

    def chests(self, kid):
        return self.db.execute('SELECT * FROM quest_chests WHERE kid=? ORDER BY day', (kid,)).fetchall()

    def quest_board(self, kid, finished):
        moves = (date.fromisoformat(r[0]) for r in self.db.execute(
            'SELECT day FROM quest_moves WHERE kid=?', (kid,)))
        return quests.board(kid, date.fromtimestamp(self.now), finished, moves, self.chests(kid))

    def quest_reward(self, data, opening):
        require(set(data) == {'kid', 'date'})
        kid = choice(data.get('kid'), KIDS)
        day = data.get('date')
        require(isinstance(day, str))
        previous = self.profile(kid)
        # The request transaction serializes taps from a second device. Only
        # the oldest fully earned chest can be opened, even after midnight.
        if opening:
            require(day == previous['quests']['ready'], 'Check your quest chest again.', 409)
            self.db.execute('INSERT INTO quest_chests(kid,day,opened) VALUES (?,?,?)',
                            (kid, day, int(self.now)))
            self.credit(kid, 'chest', day, quests.CHEST_POINTS)
        else:
            require(any(t['day'] == day for t in previous['quests']['titles']),
                    'Earn this title first.', 409)
        self.db.execute('UPDATE quest_chests SET equipped=(day=?) WHERE kid=?', (day, kid))
        current = self.profile(kid)
        return dict(profile=current, points=quests.CHEST_POINTS if opening else 0,
                    newMedals=new_medals(previous['achievements'], current['achievements']))

    def use_pass(self, data, *, player=False):
        kid = choice(data.get('kid'), KIDS)
        day = data.get('date')
        require(isinstance(day, str) and re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}', day))
        used = int(self.now)
        # Player and parent can confirm on two screens at once. Only the first
        # update to this child's dated, unspent pass can succeed.
        earned = number(data.get('earnedAt'), 0, 2**53 - 1) if player else None
        changed = self.db.execute("""
            UPDATE pop_passes SET used=? WHERE kid=? AND day=? AND used IS NULL
            AND (? IS NULL OR earned=?)""", (used, kid, day, earned, earned))
        require(changed.rowcount, 'This game time pass is no longer available.', 409)
        return dict(kid=kid, date=day, usedAt=used, minutes=60)

    def paused_quiz(self, kid):
        # A switch to an ordinary lesson frees the active slot. Restore any
        # answers already submitted instead of dealing another set of questions.
        return self.db.execute("""
            SELECT * FROM rounds r WHERE kid=? AND mode='pop' AND level=?
            AND ended IS NOT NULL AND result IS NULL
            AND EXISTS (SELECT 1 FROM attempts WHERE round_id=r.id)
            ORDER BY ended DESC LIMIT 1""", (kid, self.quiz_day.toordinal())).fetchone()

    def pop_status(self, kid, score=None, practiced=False, *, readiness=False):
        """Include the quiz or practice being finished in this transaction."""
        if self.quiz_mode == 'off':
            return None
        day = self.quiz_day.isoformat()
        close = int(time.mktime((self.quiz_day + timedelta(days=7)).timetuple()))
        grant = self.db.execute('SELECT earned,used FROM pop_passes WHERE kid=? AND day=?',
                                (kid, day)).fetchone()
        attempts, best, last = self.db.execute("""
            SELECT count(*),max(json_extract(result,'$.correct')),max(ended) FROM rounds
            WHERE kid=? AND mode='pop' AND level=? AND result IS NOT NULL""",
            (kid, self.quiz_day.toordinal())).fetchone()
        # While writing the receipt the final answer is already saved but
        # this attempt does not have a result in the database yet.
        if score is not None:
            attempts += 1
            best = max(best or 0, score)
            last = self.now
        details = dict(date=day, count=POP_SIZE, minutes=60, best=best, attempts=attempts,
                       earnedAt=grant and grant['earned'], usedAt=grant and grant['used'],
                       minPercent=QUIZ_PERCENT[self.quiz_mode], endsAt=close, **{'pass': self.quiz_pass})
        if readiness and not attempts and not grant:
            details['available'] = pop_quiz.available(self.db, kid, self.now)
        if self.quiz_mode == 'challenge':
            state = 'open' if not grant else ('earned' if grant['used'] is None else 'used')
            return dict(details, state=state, retryAt=None, maxAttempts=None,
                        paused=state == 'open' and self.paused_quiz(kid) is not None,
                        practiceRequired=False, practiceCount=pop_quiz.PRACTICE_SIZE, refreshIn=None)

        retry = last + POP_WAIT if last is not None and attempts < POP_TRIES and not grant else None
        practice_count = (pop_quiz.FINAL_PRACTICE_SIZE if attempts >= POP_TRIES - 1
                          else pop_quiz.PRACTICE_SIZE)
        required = False
        if grant:
            state = 'earned' if grant['used'] is None else 'used'
        elif self.now >= close or attempts >= POP_TRIES or (retry is not None and retry >= close):
            state = 'closed'
        else:
            if attempts and not practiced:
                # Match the completed practice to the latest attempt, even
                # if several rounds share a timestamp. A warm-up has attempt 0.
                required = self.db.execute("""
                    SELECT 1 FROM rounds WHERE kid=? AND level=? AND mode='prep'
                    AND started>=? AND json_extract(result,'$.popQuiz.attempts')=?
                    AND json_extract(result,'$.total')=? LIMIT 1""",
                    (kid, self.quiz_day.toordinal(), last, attempts, practice_count)).fetchone() is None
            if retry is not None and self.now < retry:
                state = 'cooldown'
            else:
                state = 'practice' if required else 'open'
        refresh = math.ceil(retry - self.now) if state == 'cooldown' else None
        return dict(details, state=state,
                    retryAt=retry if state == 'cooldown' else None,
                    paused=state == 'open' and self.paused_quiz(kid) is not None,
                    maxAttempts=POP_TRIES, practiceRequired=required, practiceCount=practice_count,
                    refreshIn=refresh)

    def check_quiz(self, kid, mode):
        status = self.pop_status(kid)
        require(status and status['state'] in ('open', 'cooldown', 'practice'), 'This pop quiz is not open.', 409)
        if mode == 'pop':
            require(status['state'] != 'cooldown', 'Wait one hour after your last quiz to try again.', 409)
            require(not status['practiceRequired'], 'Finish your quiz practice before trying again.', 409)
        return status

    def wallet_version(self, kid):
        # Spending and then earning the same amount must not revive an old preview.
        # Both histories are append-only. Preserve old versions for untouched wallets.
        return self.db.execute("""
            SELECT coalesce(max(id),0) + (SELECT count(*) FROM activity_credits WHERE kid=?)
            FROM ledger WHERE kid=?""", (kid, kid)).fetchone()[0]

    def recent_rewards(self, kid):
        return [dict(id=r['id'], name=r['reward'], cost=-r['delta'], at=int(r['at']))
                for r in self.db.execute("""
                    SELECT id,reward,delta,at FROM redeemed_rewards WHERE kid=?
                    ORDER BY id DESC LIMIT 10""", (kid,))]

    def recent_deductions(self, kid):
        return [dict(id=r['id'], cost=-r['delta'], at=int(r['at']))
                for r in self.db.execute("""
                    SELECT id,delta,at FROM ledger JOIN sportsmanship_deductions ON id=ledger_id
                    WHERE kid=? ORDER BY id DESC LIMIT 10""", (kid,))]

    def deduct_sportsmanship(self, data):
        kid = choice(data.get('kid'), KIDS)
        amount = number(data.get('amount'))
        self.active(kid)
        balance = self.balances(kid)[0]
        require(balance == number(data.get('points'), 0, 2**53 - 1)
                and self.wallet_version(kid) == number(data.get('walletVersion'), 0, 2**53 - 1),
                'The balance changed. Please refresh and review the amount again.', 409)
        require(amount <= balance, 'Choose an amount within the available balance.', 409)
        # Existing ledgers require a label for every debit. Mark deductions by ID
        # so a real reward with the same name is still a redemption.
        entry = self.db.execute('INSERT INTO ledger (kid,at,delta,reward) VALUES (?,?,?,?)',
                                (kid, self.now, -amount, 'Chess sportsmanship'))
        self.db.execute('INSERT INTO sportsmanship_deductions (ledger_id) VALUES (?)', (entry.lastrowid,))

    def redeem(self, data, *, player=False):
        # Both checkout screens validate the offer and debit inside one transaction.
        kid = choice(data.get('kid'), KIDS)
        self.active(kid)
        reward = self.db.execute('SELECT * FROM rewards WHERE id=?', (number(data.get('id')),)).fetchone()
        balance = self.balances(kid)[0]
        if player:
            version = number(data.get('walletVersion'), 0, 2**53 - 1)
            require(version == self.wallet_version(kid), 'Your balance changed. Check your rewards again.', 409)
        require(reward and reward['cost'] == number(data.get('cost'), 1, 9999)
                and reward['name'] == data.get('name') and balance == number(data.get('points'), 0, 2**53 - 1),
                'The reward or balance changed. Please refresh.', 409)
        require(balance >= reward['cost'], 'More points are needed.', 409)
        entry = self.db.execute('INSERT INTO ledger (kid,at,delta,reward) VALUES (?,?,?,?)',
                                (kid, self.now, -reward['cost'], reward['name']))
        return dict(id=entry.lastrowid, name=reward['name'], cost=reward['cost'], at=int(self.now),
                    before=balance, after=balance - reward['cost'])

    def family(self):
        goal = dict(self.db.execute('SELECT name,target,redeemed FROM family_goal WHERE id=1').fetchone())
        today = date.fromtimestamp(self.now)
        days, checks = {}, {}
        for kid in KIDS:
            self.active(kid)  # A timer on the other computer might have expired.
            dates = {subject: set() for subject in SUBJECTS}
            for r in self.finished(kid):
                if r['mode'] not in REVIEW_ONLY and r['total'] >= ROUND_SIZE and r['accuracy'] >= 80:
                    key = 'math' if r['subject'] == 'fractions' else r['subject']
                    if key in dates:
                        dates[key].add(date.fromtimestamp(r['at']))
            days[kid] = len(dates['math'] & dates['typing'])
            checks[kid] = {subject: today in dates[subject] for subject in SUBJECTS}
        return dict(goal, days=days, today=checks, ready=all(n >= goal['target'] for n in days.values()))

    def typing_keys(self, kid):
        return {key: dict(hits=hits, misses=misses)
                for key, hits, misses in self.db.execute("""
                    SELECT k.expected, sum(k.hits), sum(k.misses)
                    FROM typing_keys k JOIN attempts a ON a.id=k.attempt_id
                    JOIN rounds r ON r.id=a.round_id
                    WHERE r.kid=? GROUP BY k.expected""", (kid,))}

    def history(self, kid, subject, limit=200):
        history = {}
        # Limit attempts before joining. One prompt may have multiple weak keys.
        rows = self.db.execute("""
            WITH recent AS (
                SELECT a.id, a.question, a.correct, a.mistakes, a.at
                FROM attempts a JOIN rounds r ON a.round_id=r.id
                WHERE r.kid=? AND (r.subject=? OR (r.mode='checkpoint' AND json_extract(a.question,'$.kind')=?))
                ORDER BY a.id DESC LIMIT ?
            )
            SELECT recent.*, k.expected, k.misses FROM recent
            LEFT JOIN typing_keys k ON k.attempt_id=recent.id AND k.misses>0
            ORDER BY recent.id DESC""", (kid, subject, subject, limit))
        for row in rows:
            if row['id'] not in history:
                history[row['id']] = dict(question=json.loads(row['question']),
                                          correct=bool(row['correct'] and not row['mistakes']),
                                          mistakes=row['mistakes'], at=int(row['at']), missed={})
            if row['expected'] is not None:
                history[row['id']]['missed'][row['expected']] = row['misses']
        return list(history.values())

    def schedule(self, kid, milestone):
        # Freeze a deck at the milestone. Only submitted work from completed
        # sessions is eligible, including older work beyond the adaptive window.
        rows = self.db.execute("""
            SELECT a.question, a.correct, a.mistakes FROM attempts a
            JOIN rounds r ON r.id=a.round_id
            WHERE r.kid=? AND r.mode NOT IN ('pop','prep') AND r.result IS NOT NULL AND json_extract(r.result,'$.total')>=?
            ORDER BY a.id DESC""", (kid, ROUND_SIZE))
        history = [dict(question=json.loads(q), correct=bool(correct and not mistakes))
                   for q, correct, mistakes in rows]
        self.db.execute('INSERT INTO checkpoints (kid,milestone,questions) VALUES (?,?,?)',
                        (kid, milestone, json.dumps(review_deck(history))))

    def focus(self, kid, subject):
        # Answers stay on the server until submission.
        priorities = curriculum.recurring(self.history(kid, subject, -1))
        if subject == 'chess':
            # A prompt such as "What is this piece called?" needs its picture.
            return list(dict.fromkeys(q['skill'] for q in priorities))[:2]
        return [q['prompt'] for q in priorities[:2]]

    def checkpoint(self, kid, full):
        if kid != 'fox':
            return None
        due, pending = self.db.execute("""
            SELECT min(milestone),count(*) FROM checkpoints
            WHERE kid=? AND questions IS NOT NULL""", (kid,)).fetchone()
        return dict(sessions=len(full), due=due, pending=pending,
                    nextAt=(len(full) // CHECKPOINT_INTERVAL + 1) * CHECKPOINT_INTERVAL)

    def finished(self, kid):
        # Keep a timeout receipt for retries, but don't count a timer the child
        # left running without answering as practice time or a completed round.
        if kid not in self._receipts:
            rows = self.db.execute("""
                SELECT subject, mode, level, ended, result FROM rounds
                WHERE kid = ? AND result IS NOT NULL
                AND EXISTS (SELECT 1 FROM attempts WHERE round_id=rounds.id)
                ORDER BY ended DESC, rowid DESC""", (kid,))
            self._receipts[kid] = [
                dict(subject=r['subject'], mode=r['mode'], level=r['level'],
                     at=int(r['ended']), **json.loads(r['result'])) for r in rows]
        return self._receipts[kid]

    def track(self, kid, subject, finished):
        levels = [dict(level, plays=0, best=None, completed=False)
                  for level in lesson_list(kid, subject)]
        for r in finished:
            if r['subject'] == subject and r['mode'] == 'level':
                level = levels[r['level'] - 1]
                level['plays'] += 1
                level['best'] = max(level['best'] or 0, r['accuracy'])
                level['completed'] |= r['completed']
        current = next((x['id'] for x in levels if not x['completed']), len(levels))
        for level in levels:
            level['locked'] = level['id'] > current
        drills = (literacy.drills() if subject == 'reading' else [] if subject in ('fractions', 'chess')
                  else curriculum.drills(kid, subject))
        track = dict(current=current, levels=levels, drills=drills)
        if kid == 'bear' and subject == 'chess':
            track['firstMoves'] = self.first_moves_progress(kid)
        return track

    def coaching(self, kid):
        result = {area: {} for area in COACH_LESSONS[kid]}
        for area, lesson, runs, clean, latest, last_miss in self.db.execute("""
                SELECT area, lesson, count(*), sum(clean), max(id),
                       max(CASE WHEN clean=0 THEN id END)
                FROM coach_runs WHERE kid=? GROUP BY area,lesson""", (kid,)):
            result[area][lesson] = dict(runs=runs, clean=clean, latest=latest, missed=last_miss)
        if kid == 'fox':
            # Seed initial practice from both orientations in math and mixed rounds.
            prior = {}
            for prompt, correct in self.db.execute("""
                    SELECT json_extract(a.question,'$.prompt'), a.correct
                    FROM attempts a JOIN rounds r ON r.id=a.round_id
                    WHERE r.kid=? AND json_extract(a.question,'$.kind')='math'
                    AND instr(json_extract(a.question,'$.prompt'),'×')>0
                    ORDER BY a.id DESC LIMIT 600""", (kid,)):
                match = re.fullmatch(r'(\d+) × (\d+)', prompt)
                if match:
                    a, b = sorted(map(int, match.groups()), reverse=True)
                    if 6 <= a <= 12 and b >= 2:
                        history = prior.setdefault(f'{a}x{b}', [])
                        if len(history) < 3:
                            history.append(bool(correct))
            result['prior'] = prior
        return result

    def log_coach(self, data):
        """The saved run and its credit share a transaction and a retry ticket."""
        require(set(data) == {'kid', 'area', 'lesson', 'clean', 'ticket'})
        kid = choice(data['kid'], KIDS)
        area = choice(data['area'], tuple(COACH_LESSONS[kid]))
        lesson = choice(data['lesson'], COACH_LESSONS[kid][area])
        clean, ticket = data['clean'], data['ticket']
        require(type(clean) is bool)
        validate_ticket(ticket)
        points = COACH_POINTS[area]
        existing = self.db.execute('SELECT kid,area,lesson,clean FROM coach_runs WHERE ticket=?',
                                   (ticket,)).fetchone()
        if existing:
            require(tuple(existing) == (kid, area, lesson, clean))
            credit = self.db.execute('SELECT delta FROM activity_credits WHERE ticket=?', (ticket,)).fetchone()
            points = credit[0] if credit else 0
        else:
            require(not self.db.execute('SELECT 1 FROM activity_credits WHERE ticket=?', (ticket,)).fetchone())
            run = self.db.execute('INSERT INTO coach_runs(ticket,kid,area,lesson,clean,at) VALUES(?,?,?,?,?,?)',
                                  (ticket, kid, area, lesson, clean, self.now))
            if points:
                self.credit(kid, area, str(run.lastrowid), points, ticket)
        return self.receipt(kid, points, coach=self.coaching(kid))

    def dictionary_progress(self, kid):
        if kid != 'fox':
            return None
        lessons = [dict(done=0, independent=0) for _ in range(DICTIONARY_LESSONS)]
        for lesson, done, independent in self.db.execute("""
                SELECT lesson,count(*),sum(independent) FROM dictionary_cards
                WHERE kid=? GROUP BY lesson""", (kid,)):
            lessons[lesson] = dict(done=done, independent=independent)
        return lessons

    def complete_dictionary_card(self, data):
        """Keep first-try history immutable. Only explicit new replays earn again."""
        fields = {'kid', 'lesson', 'step', 'independent'}
        require(set(data) in (fields, fields | {'ticket', 'replay'}))
        kid = choice(data['kid'], ('fox',))
        lesson = number(data['lesson'], 0, DICTIONARY_LESSONS - 1)
        step = number(data['step'], 0, DICTIONARY_STEPS - 1)
        independent = data['independent']
        require(type(independent) is bool)
        ticket, replay = data.get('ticket'), data.get('replay', False)
        if 'ticket' in data:
            validate_ticket(ticket)
            require(type(replay) is bool)
        progress = self.dictionary_progress(kid)
        current = progress[lesson]
        require(step <= current['done'], 'Please reopen this lesson.', 409)
        source = f'{lesson}:{step}'
        if replay:
            require(current['done'] == DICTIONARY_STEPS, 'Finish this lesson before replaying it.', 409)
            source += f':{ticket}'
        if ticket:
            previous = self.db.execute(
                'SELECT kid,area,source,delta FROM activity_credits WHERE ticket=?', (ticket,)).fetchone()
            if previous:
                require(tuple(previous[:3]) == (kid, 'dictionary', source))
                return self.receipt(kid, previous['delta'], dictionary=progress)
            require(not self.db.execute('SELECT 1 FROM coach_runs WHERE ticket=?', (ticket,)).fetchone())
        points = 0
        if replay:
            points = DICTIONARY_REPLAY_POINTS
        elif step == current['done']:
            self.db.execute('INSERT INTO dictionary_cards (kid,lesson,step,independent) VALUES (?,?,?,?)',
                            (kid, lesson, step, independent))
            current['done'] += 1
            current['independent'] += int(independent)
            points = DICTIONARY_POINTS
        if points:
            self.credit(kid, 'dictionary', source, points, ticket)
        return self.receipt(kid, points, dictionary=progress)

    def first_moves_progress(self, kid):
        row = self.db.execute('SELECT progress FROM first_moves WHERE kid=?', (kid,)).fetchone()
        return json.loads(row['progress']) if row else dict(done=[], current=None, streak=0)

    def play_first_moves(self, data):
        """Save independent moves separately from scored rounds and previously earned stars."""
        kid = choice(data.get('kid'), ('bear',))
        action = choice(data.get('action'), ('start', 'try', 'help'))
        lesson = choice(data.get('lesson'), first_moves.LESSONS)
        state = self.first_moves_progress(kid)
        require(first_moves.LESSONS.index(lesson) <= len(state['done']), 'Try the next piece first.')
        current = state['current']
        same = current is not None and current['lesson'] == lesson
        reply = dict(firstMoves=state, finished=False)
        if action == 'start':
            if same:
                return reply
        else:
            require(same and data.get('id') == current['id'], 'Please reopen this lesson.', 409)
            if action == 'try':
                square = data.get('square')
                require(isinstance(square, str) and re.fullmatch('[a-e][1-5]', square))
                reply.update(first_moves.grade(current, square))

        # Help and misses both give a fresh board and restart the pair of independent moves.
        state['streak'] = state['streak'] + 1 if reply.get('correct') else 0
        if state['streak'] == 2:
            if lesson not in state['done']:
                state['done'].append(lesson)
            state.update(current=None, streak=0)
            reply['finished'] = True
            today = date.fromtimestamp(self.now)
            added = self.db.execute('INSERT OR IGNORE INTO quest_moves(kid,day) VALUES (?,?)',
                                    (kid, today.isoformat())).rowcount
            if added:
                board = self.quest_board(kid, self.finished(kid))
                if any(t['kind'] == 'moves' for t in board['tasks']):
                    reply['questCompleted'] = board['completed']
        else:
            state['current'] = first_moves.new_task(
                lesson, current if same else None, opening=not state['streak'],
                played=data.get('square') if reply.get('correct') else None)
        self.db.execute('INSERT OR REPLACE INTO first_moves (kid,progress) VALUES (?,?)',
                        (kid, json.dumps(state)))
        return reply

    def active(self, kid):
        row = self.db.execute('SELECT * FROM rounds WHERE kid=? AND ended IS NULL', (kid,)).fetchone()
        if row and row['mode'] in QUIZ_MODES and (
                self.quiz_mode == 'off' or row['level'] != self.quiz_day.toordinal()
                or self.pop_status(kid)['state'] == 'closed'):
            # A disabled or expired quiz should never block a lesson.
            self.db.execute('UPDATE rounds SET ended=? WHERE id=?', (self.now, row['id']))
            return None
        if row and self.expired(row):
            self.finish(row, self.attempts(row))
            return None
        return row

    def expired(self, row):
        return row['duration'] is not None and self.now >= row['started'] + row['duration']

    def attempts(self, row):
        return self.db.execute('SELECT * FROM attempts WHERE round_id=? ORDER BY position',
                               (row['id'],)).fetchall()

    def view(self, row, attempts):
        questions = json.loads(row['questions'])
        question = questions[len(attempts)]
        del question['answer']
        question.pop('evidence', None)
        question.pop('explain', None)
        remaining = None
        if row['duration']:
            remaining = math.ceil(row['started'] + row['duration'] - self.now)
        return dict(id=row['id'], kid=row['kid'], subject=question['kind'], mode=row['mode'],
                    level=row['level'], index=len(attempts), count=len(questions),
                    remaining=remaining, seconds=row['duration'], question=question,
                    correct=sum(r['correct'] for r in attempts))

    def profile(self, kid):
        row = self.active(kid)
        finished = self.finished(kid)
        full = sessions(finished)
        points, earned = self.balances(kid)
        today = date.fromtimestamp(self.now)
        daily = [r for r in finished if date.fromtimestamp(r['at']) == today]
        extra = extra_subject(kid)
        return dict(kid=kid, points=points, earned=earned, rounds=len(finished),
                    dictionary=self.dictionary_progress(kid), coach=self.coaching(kid),
                    achievements=self.achievements(kid, finished),
                    quests=self.quest_board(kid, finished),
                    checkpoint=self.checkpoint(kid, full), typingDue=typing_due(full),
                    today=dict(rounds=len(daily), correct=sum(r['correct'] for r in daily),
                               total=sum(r['total'] for r in daily)),
                    math=dict(self.track(kid, 'math', finished), focus=self.focus(kid, 'math')),
                    chess=dict(self.track(kid, 'chess', finished), focus=self.focus(kid, 'chess'),
                               finishing=chess_finish.progress(self.db, kid)),
                    typing=dict(self.track(kid, 'typing', finished), keys=self.typing_keys(kid),
                                focus=self.focus(kid, 'typing'),
                                plan=self.typing_plan(finished)),
                    rewards=self.rewards(), family=self.family(), popQuiz=self.pop_status(kid, readiness=True),
                    popPasses=self.pop_passes(kid),
                    walletVersion=self.wallet_version(kid), redemptions=self.recent_rewards(kid),
                    deductions=self.recent_deductions(kid),
                    active=self.view(row, self.attempts(row)) if row else None,
                    **{extra: dict(self.track(kid, extra, finished), focus=self.focus(kid, extra))})

    def typing_plan(self, finished):
        # A practice day is about showing up. The family goal separately rewards accuracy.
        days = Counter(date.fromtimestamp(r['at']) for r in finished
                       if r['subject'] == 'typing' and r['total'] >= ROUND_SIZE)
        today = date.fromtimestamp(self.now)
        return dict(day=min(len(days) + int(today not in days), 30),
                    days=len(days), rounds=days[today])

    def start(self, data):
        kid = choice(data.get('kid'), KIDS)
        subject = choice(data.get('subject'), tracks(kid))
        mode = choice(data.get('mode'), MODES)
        if mode in QUIZ_MODES:
            quiz = self.check_quiz(kid, mode)
            # Ignore the currently selected tab. This is a mixed academic quiz.
            subject = 'math'
        if subject == 'reading':
            require(mode in ('level', 'review', 'drill'))
        if subject in ('fractions', 'chess'):
            require(mode in ('level', 'review', 'checkpoint'))
        duration = None
        count = ROUND_SIZE
        row = self.active(kid)
        track = self.track(kid, subject, self.finished(kid))
        level = track['current']
        if mode == 'level':
            level = number(data.get('level', level), 1, level)
        elif mode == 'flash':
            require(kid == 'fox' and subject == 'math')
            level = number(data.get('level'), 0, MIXED_TABLES)
        elif mode in QUIZ_MODES:
            subject, level = 'mixed', self.quiz_day.toordinal()
        elif mode == 'checkpoint':
            require(kid == 'fox')
            deck = self.db.execute("""
                SELECT milestone,questions FROM checkpoints WHERE kid=? AND questions IS NOT NULL
                ORDER BY milestone LIMIT 1""", (kid,)).fetchone()
            require(deck is not None, 'There is no checkpoint due.', 409)
            level = deck['milestone']
            require(number(data.get('level', level)) == level, 'Check your next review.', 409)
            subject = 'mixed'
        elif mode == 'timed':
            duration = choice(number(data.get('seconds', 60)), (60, 120))
            count = TIMED_LIMIT
        elif mode == 'drill':
            level = number(data.get('level'), 1, len(track['drills']))
            if data.get('seconds') is not None:
                require(kid == 'fox' and subject == 'math' and level in (1, 2)
                        and number(data['seconds']) == SHEET_SECONDS)
                duration = SHEET_SECONDS
                count = SHEET_SIZE
        if row:
            if mode == 'review' and subject == 'chess':
                # A saved review may be on an earlier lesson than the current one.
                level = row['level']
            require((row['subject'], row['mode'], row['level'], row['duration']) ==
                    (subject, mode, level, duration), 'Resume or leave your other round first.', 409)
            return self.view(row, self.attempts(row))

        if mode in QUIZ_MODES:
            paused = self.paused_quiz(kid) if mode == 'pop' else None
            if paused:
                self.db.execute('UPDATE rounds SET ended=NULL WHERE id=?', (paused['id'],))
                return self.view(paused, self.attempts(paused))
            cutoff = time.mktime(self.quiz_day.timetuple())
            if mode == 'prep':
                count = quiz['practiceCount']
                questions = pop_quiz.practice_deck(self.db, kid, cutoff, count, history_cutoff=self.now)
            else:
                count = POP_SIZE
                if self.quiz_mode == 'challenge':
                    questions = pop_quiz.challenge_deck(self.db, kid, self.now)
                else:
                    questions = pop_quiz.deck(self.db, kid, self.now)
            require(len(questions) == count, 'Finish a few more lessons first.', 409)
        elif mode == 'checkpoint':
            questions = json.loads(deck['questions'])
        elif mode == 'flash':
            questions = flash_quiz(level, self.history(kid, subject, -1))
        else:
            history = self.history(kid, subject, -1 if mode == 'review' else 200)
            if subject == 'chess':
                if mode == 'review':
                    level = review_level(level, history)
                questions = chess_lessons.questions(kid, level, history, count)
            elif subject == extra_subject(kid):
                questions = extra_questions(subject, mode, level, history, count)
            else:
                questions = curriculum.generate(kid, subject, mode, level, history, count)
        self.db.execute("""
            INSERT INTO rounds (id,kid,subject,mode,level,started,duration,questions)
            VALUES (?,?,?,?,?,?,?,?)""",
            (secrets.token_urlsafe(24), kid, subject, mode, level, self.now, duration,
             json.dumps(questions)))
        return self.view(self.active(kid), [])

    def record(self, row, question, attempts, data):
        answer = data.get('answer')
        require(isinstance(answer, str) and 0 < len(answer) <= 500, 'Enter your answer.')
        previous = attempts[-1]['at'] if attempts else row['started']
        wall_ms = max(100, round((self.now - previous) * 1000))
        elapsed = data.get('elapsed')
        if elapsed is not None:
            wall_ms = min(wall_ms, max(100, number(elapsed, 0, 2**53 - 1)))
        ms = min(300000, wall_ms)
        target = question['answer']
        if question['kind'] == 'typing':
            if row['kid'] == 'bear' and not question.get('caseSensitive'):
                answer = answer.lower()
            missed = data.get('missed', {})
            require(isinstance(missed, dict))
            for key, count in missed.items():
                require(len(key) == 1 and key in target)
                number(count, 0, 100000)
            mistakes = max(number(data.get('mistakes', 0), 0, 100000),
                           number(sum(missed.values()), 0, 100000))
            correct = answer == target
            matched = Counter(b for a, b in zip(answer, target) if a == b)
            hits = sum(matched.values())
            tries = max(len(answer), len(target)) + mistakes
        elif question['kind'] in ('reading', 'fractions', 'chess'):
            require(answer in question['choices'], 'Choose one of the answers.')
            correct = answer == target
            mistakes, hits, tries = 0, int(correct), 1
        elif 'r' in target:
            match = re.fullmatch(r'([0-9]{1,8})\s*[rR]\s*([0-9]{1,8})', answer.strip())
            require(match, 'Enter the answer and remainder, like 7 R 2.')
            correct = tuple(map(int, match.groups())) == tuple(map(int, target.split('r')))
            mistakes, hits, tries = 0, int(correct), 1
        else:
            require(re.fullmatch(r'[0-9]{1,8}', answer.strip()), 'Please type a number.')
            correct = int(answer) == int(target)
            mistakes, hits, tries = 0, int(correct), 1
        # Store the exercise and performance, never the child's raw keystrokes.
        attempt = self.db.execute("""
            INSERT INTO attempts (round_id,position,at,question,skill,correct,mistakes,hits,tries,ms)
            VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (row['id'], len(attempts), self.now, json.dumps(question), question['skill'],
             correct, mistakes, hits, tries, ms))
        if question['kind'] == 'typing':
            self.db.executemany("""
                INSERT INTO typing_keys (attempt_id,expected,hits,misses) VALUES (?,?,?,?)""",
                [(attempt.lastrowid, key, matched[key], missed.get(key, 0))
                 for key in set(matched) | set(missed)])

    def submit(self, action, data):
        key = data.get('id')
        require(isinstance(key, str) and re.fullmatch(r'[A-Za-z0-9_-]{32}', key))
        row = self.db.execute('SELECT * FROM rounds WHERE id=?', (key,)).fetchone()
        require(row, 'This round was not found.', 404)
        attempts = self.attempts(row)
        result = json.loads(row['result']) if row['result'] else None
        if row['mode'] in QUIZ_MODES and not result:
            require(row['level'] == self.quiz_day.toordinal(), 'That quiz has ended.', 409)
            self.check_quiz(row['kid'], row['mode'])
        if row['ended'] is None and self.expired(row):
            result = self.finish(row, attempts)
        if action == 'quit':
            if row['ended'] is None and result is None:
                self.db.execute('UPDATE rounds SET ended=? WHERE id=?', (self.now, key))
            return dict(ok=True)
        require(row['ended'] is None or result, 'This round has ended.', 409)
        if action == 'finish':
            require(result or row['duration'], 'Please finish all the questions.', 409)
            return result or self.finish(row, attempts)

        position = number(data.get('index'), 0, TIMED_LIMIT - 1)
        require(position <= len(attempts), 'Resume your current question.', 409)
        if result and position == len(attempts):
            return dict(correct=False, answer='', round=None, result=result)
        questions = json.loads(row['questions'])
        if position == len(attempts):
            self.record(row, questions[position], attempts, data)
            attempts = self.attempts(row)
            if len(attempts) == len(questions):
                result = self.finish(row, attempts)
        question = questions[position]
        response = dict(correct=bool(attempts[position]['correct']), answer=question['answer'],
                        evidence=question.get('evidence'),
                        round=None if result else self.view(row, attempts), result=result)
        if question['kind'] == 'chess':
            response['explain'] = question['explain']
        return response

    def finish(self, row, attempts):
        kid, mode = row['kid'], row['mode']
        finished = self.finished(kid)
        replay = mode == 'level' and any(r['completed'] and r['mode'] == mode
                                         and r['subject'] == row['subject'] and r['level'] == row['level']
                                         for r in finished)
        hits = sum(a['hits'] for a in attempts)
        accuracy = percent(hits, sum(a['tries'] for a in attempts))
        correct = sum(a['correct'] for a in attempts)
        paid = sum(a['correct'] and percent(a['hits'], a['tries']) >= 80 for a in attempts)
        completed = accuracy >= 80 if mode == 'level' else bool(attempts)
        evidence = [a for a in attempts if json.loads(a['question']).get('findLine')] if row['subject'] == 'reading' else []
        supported = sum(a['correct'] for a in evidence)
        if mode == 'level' and evidence and not supported:
            completed = False
        if mode == 'pop':
            # A typing prompt and a math question are each worth one answer.
            paid = 0
            accuracy = percent(correct, POP_SIZE)
            completed = len(attempts) == POP_SIZE and correct >= self.quiz_pass
            if completed:
                self.db.execute("""INSERT INTO pop_passes(kid,day,round_id,earned) VALUES (?,?,?,?)""",
                                (kid, self.quiz_day.isoformat(), row['id'], int(self.now)))
        elif mode == 'prep':
            paid = 0
            accuracy = percent(correct, len(attempts))
        elif mode == 'checkpoint':
            # A checkpoint is complete at any score and never changes the wallet.
            paid = 0
            accuracy = sum(percent(a['hits'], a['tries']) for a in attempts) // len(attempts)
            self.db.execute('UPDATE checkpoints SET questions=NULL WHERE kid=? AND milestone=?',
                            (kid, row['level']))
        points = paid * (1 if replay or row['duration'] or mode == 'flash' else 2)
        unlocked = None
        if mode == 'level' and completed and not replay:
            points += 10
            if row['level'] < len(lesson_list(kid, row['subject'])):
                unlocked = row['level'] + 1
        ms = sum(a['ms'] for a in attempts)
        ended = self.now
        seconds = math.ceil(ms / 1000)
        if row['duration']:
            ended = min(ended, row['started'] + row['duration'])
            seconds = max(0, math.ceil(ended - row['started']))
        if points:
            self.db.execute('INSERT INTO ledger (kid,at,delta,round_id) VALUES (?,?,?,?)',
                            (kid, ended, points, row['id']))
        full = sessions(finished)
        due = None
        if mode not in REVIEW_ONLY and len(attempts) >= ROUND_SIZE:
            full.insert(0, row)
            if kid == 'fox' and len(full) % CHECKPOINT_INTERVAL == 0:
                due = len(full)
        result = dict(correct=correct, total=len(attempts), count=len(json.loads(row['questions'])),
                      checkpointDue=due, typingDue=typing_due(full),
                      points=points, paid=paid,
                      balance=self.balances(kid)[0], completed=completed, replay=replay,
                      unlocked=unlocked, wpm=speed(hits, ms) if row['subject'] == 'typing' else None,
                      accuracy=accuracy, rounds=len(finished) + bool(attempts), seconds=seconds)
        if evidence:
            result.update(evidenceCorrect=supported, evidenceTotal=len(evidence))
        if len(attempts) >= ROUND_SIZE and mode not in ('prep', 'checkpoint'):
            previous = self.achievements(kid, finished)
            just_finished = dict(result, at=int(ended), subject=row['subject'], mode=mode, level=row['level'])
            updated = [*finished, just_finished]
            unlocked_medals = new_medals(previous, self.achievements(kid, updated))
            if unlocked_medals:
                result['newMedals'] = unlocked_medals
            if mode != 'pop':
                before = self.quest_board(kid, finished)['completed']
                after = self.quest_board(kid, updated)['completed']
                if after > before:
                    result['questCompleted'] = after
        if mode in QUIZ_MODES:
            result['popQuiz'] = self.pop_status(kid, score=correct if mode == 'pop' else None,
                                               practiced=mode == 'prep', readiness=True)
            if mode == 'prep':
                tricky = Counter(a['skill'] for a in attempts if not a['correct'] or a['mistakes'])
                result['practiceFocus'] = tricky.most_common(1)[0][0] if tricky else None
        self.db.execute('UPDATE rounds SET ended=?,result=? WHERE id=?',
                        (ended, json.dumps(result), row['id']))
        if due:
            self.schedule(kid, due)
        self._receipts.pop(kid, None)
        return result

    def report(self, kid):
        self.active(kid)  # Settle a timer even when the child closed their browser.
        points, earned = self.balances(kid)
        finished = self.finished(kid)
        week = [(date.fromtimestamp(self.now) - timedelta(days=n)) for n in range(6, -1, -1)]
        daily = {d: dict(date=d.isoformat(), seconds=0, rounds=0, correct=0, total=0, points=0)
                 for d in week}
        for r in finished:
            day = daily.get(date.fromtimestamp(r['at']))
            if day:
                day['rounds'] += 1
                for name in ('seconds', 'correct', 'total'):
                    day[name] += r[name]
        weekly_credits = Counter()
        for at, delta, area in self.db.execute(
                'SELECT at,delta,area FROM wallet_entries WHERE kid=? AND delta>0', (kid,)):
            day = daily.get(date.fromtimestamp(at))
            if day:
                day['points'] += delta
                weekly_credits[area] += delta

        correct = sum(r['correct'] for r in finished)
        total = sum(r['total'] for r in finished)
        result = dict(kid=kid, points=points, earned=earned, rounds=len(finished), popQuiz=self.pop_status(kid, readiness=True),
                      dictionary=self.dictionary_progress(kid), coach=self.coaching(kid),
                      achievements=self.achievements(kid, finished),
                      quests=self.quest_board(kid, finished),
                      popPasses=self.pop_passes(kid),
                      walletVersion=self.wallet_version(kid), deductions=self.recent_deductions(kid),
                      checkpoint=self.checkpoint(kid, sessions(finished)), typingDue=typing_due(sessions(finished)),
                      daily=list(daily.values()), weeklyCredits=weekly_credits,
                      recent=finished[:30], correct=correct, total=total,
                      seconds=sum(r['seconds'] for r in finished), accuracy=percent(correct, total),
                      skills=[])
        groups = self.db.execute("""
            SELECT json_extract(a.question,'$.kind') AS kind, a.skill, sum(a.correct) AS correct, count(*) AS total,
                   sum(a.hits) AS hits, sum(a.tries) AS tries, sum(a.ms) AS ms, max(a.at) AS last
            FROM attempts a JOIN rounds r ON r.id=a.round_id
            WHERE r.kid=? GROUP BY kind, a.skill ORDER BY last DESC""", (kid,)).fetchall()
        for s in groups:
            result['skills'].append(dict(subject=s['kind'], skill=s['skill'], correct=s['correct'],
                                        total=s['total'], accuracy=percent(s['hits'], s['tries']),
                                        wpm=speed(s['hits'], s['ms']) if s['kind'] == 'typing' else None,
                                        last=int(s['last'])))
        for subject in tracks(kid):
            track = self.track(kid, subject, finished)
            rows = [s for s in groups if s['kind'] == subject]
            hits = sum(s['hits'] for s in rows)
            result[subject] = dict(current=track['current'], levels=len(track['levels']),
                                   drills=track['drills'], focus=self.focus(kid, subject),
                                   completed=sum(x['completed'] for x in track['levels']),
                                   correct=sum(s['correct'] for s in rows), total=sum(s['total'] for s in rows),
                                   accuracy=percent(hits, sum(s['tries'] for s in rows)))
            if 'firstMoves' in track:
                result[subject]['firstMoves'] = track['firstMoves']
            if subject == 'chess':
                result[subject]['finishing'] = chess_finish.progress(self.db, kid)
            if subject == 'reading':
                stories = [r for r in finished if r.get('evidenceTotal')]
                result[subject].update(stories=len(stories),
                                       storyCorrect=sum(r['correct'] for r in stories),
                                       storyTotal=sum(r['total'] for r in stories),
                                       evidenceCorrect=sum(r['evidenceCorrect'] for r in stories),
                                       evidenceTotal=sum(r['evidenceTotal'] for r in stories))
            if subject == 'typing':
                result[subject]['keys'] = self.typing_keys(kid)
                result[subject]['plan'] = self.typing_plan(finished)
                result['wpm'] = speed(hits, sum(s['ms'] for s in rows))
        return result

    def dashboard(self):
        return dict(kids=[self.report(kid) for kid in KIDS], rewards=self.rewards(), family=self.family(),
                    redemptions=[dict(kid=r['kid'], name=r['reward'], cost=-r['delta'], at=int(r['at']))
                                 for r in self.db.execute("""
                                     SELECT * FROM redeemed_rewards ORDER BY id DESC LIMIT 30""")])

    def manage(self, action, data):
        if action == 'pop-quiz/use':
            self.use_pass(data)
        elif action in ('family', 'family/redeem'):
            family = self.family()
            require(family['redeemed'] is None, 'The family reward was already redeemed.', 409)
            name = reward_name(data.get('name'))
            target = number(data.get('target'), 1, 365)
            if action == 'family':
                self.db.execute('UPDATE family_goal SET name=?,target=? WHERE id=1', (name, target))
            else:
                require((name, target) == (family['name'], family['target']),
                        'The family goal changed. Please refresh.', 409)
                require(family['ready'], 'Both players need to reach the goal first.', 409)
                self.db.execute('UPDATE family_goal SET redeemed=? WHERE id=1', (int(self.now),))
        elif action == 'reward':
            name = reward_name(data.get('name'))
            cost = number(data.get('cost'), 1, 9999)
            if 'id' in data:
                changed = self.db.execute('UPDATE rewards SET name=?,cost=? WHERE id=?',
                                          (name, cost, number(data['id'])))
                require(changed.rowcount, 'That reward was removed.', 409)
            else:
                self.db.execute('INSERT INTO rewards (name,cost) VALUES (?,?)', (name, cost))
        elif action == 'remove':
            self.db.execute('DELETE FROM rewards WHERE id=?', (number(data.get('id')),))
        elif action == 'redeem':
            self.redeem(data)
        elif action == 'sportsmanship':
            self.deduct_sportsmanship(data)
        else:
            raise Problem('Unknown action.', 404)
        return self.dashboard()


class Parents:
    """Session and PIN checks are serialized inside the same write lock as redemptions."""

    def __init__(self, directory):
        self.path = directory / 'parent-pin.txt'
        self.tokens = {}
        self.failures = deque()
        if not self.path.exists():
            self.write_pin(f'{secrets.randbelow(1000000):06d}')

    def write_pin(self, pin):
        require(isinstance(pin, str) and re.fullmatch(r'[0-9]{6}', pin), 'Use a six-digit PIN.')
        tmp = self.path.with_name('.new-pin-' + secrets.token_hex(8))
        with os.fdopen(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w') as f:
            f.write(pin + '\n')
        tmp.replace(self.path)

    def verify(self, pin, now, status=401):
        while self.failures and self.failures[0] <= now - 60:
            self.failures.popleft()
        require(len(self.failures) < 6, 'Too many guesses. Try again in one minute.', 429)
        expected = self.path.read_text().strip()
        if (not isinstance(pin, str) or not re.fullmatch(r'[0-9]{6}', pin)
                or not secrets.compare_digest(pin, expected)):
            self.failures.append(now)
            raise Problem('Incorrect PIN.', status)
        self.failures.clear()

    def authorize(self, action, data, token, now):
        self.tokens = {t: end for t, end in self.tokens.items() if end > now}
        if action == 'logout':
            self.tokens.pop(token, None)
            return ''
        if action == 'login':
            self.verify(data.get('pin'), now)
            self.tokens.pop(token, None)
            token = secrets.token_urlsafe(32)
        else:
            require(token in self.tokens, 'Please enter your PIN again.', 401)
            if action == 'pin':
                self.verify(data.get('current'), now, 400)
                self.write_pin(data.get('pin'))
                self.tokens.clear()
        self.tokens[token] = now + SESSION_SECONDS
        return token


class Site:
    def __init__(self, directory, *, packs_dir=content.ROOT, quiz_mode='challenge'):
        if quiz_mode not in QUIZ_OPTIONS:
            raise ValueError('Unknown quiz mode.')
        self.quiz_mode = quiz_mode
        directory = Path(directory).expanduser().resolve()
        if directory == PUBLIC or PUBLIC in directory.parents:
            raise ValueError('Store progress outside the public folder.')
        directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        self.players = content.players(directory)
        self.packs = content.load(Path(packs_dir))
        self.path = directory / 'starlight.sqlite3'
        self.parents = Parents(directory)
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            db.execute('PRAGMA journal_mode = WAL')
            db.executescript(SCHEMA)
            db.execute('BEGIN IMMEDIATE')
            if db.execute('PRAGMA user_version').fetchone()[0] == 0:
                # Seed once. Parent edits and removals must survive every restart.
                defaults = json.loads((ROOT / 'reward-defaults.json').read_text(encoding='utf-8'))
                db.executemany('INSERT INTO rewards (name,cost) VALUES (?,?)',
                               [(reward_name(r['name']), number(r['cost'], 1, 9999)) for r in defaults])
                db.execute('PRAGMA user_version = 1')
            if db.execute('PRAGMA user_version').fetchone()[0] == 1:
                # Existing learners get one cumulative review, not a queue of old deadlines.
                practice = Practice(db, time.time(), quiz_mode=self.quiz_mode)
                count = len(sessions(practice.finished('fox')))
                if count >= CHECKPOINT_INTERVAL:
                    practice.schedule('fox', count - count % CHECKPOINT_INTERVAL)
                db.execute('PRAGMA user_version = 2')
            if db.execute('PRAGMA user_version').fetchone()[0] == 2:
                backfill_activity_points(db, time.time())
                db.execute('PRAGMA user_version = 3')
            db.commit()
        finally:
            db.close()

    def request(self, method, path, data, token=None):
        with transaction(self.path) as db:
            if path == '/api/chess-finish' and method in ('GET', 'POST'):
                kid = choice(data.get('kid'), KIDS)
                try:
                    return chess_finish.review(db, kid, time.time(), data if method == 'POST' else None), None
                except chess_finish.InvalidReview as exc:
                    raise Problem(str(exc), 409) from None
            if path == '/api/chess-match' and method in ('GET', 'POST'):
                try:
                    return chess_match.board(db, time.time(), data if method == 'POST' else None), None
                except chess_match.Conflict as exc:
                    raise Problem(str(exc), 409) from None
            practice = Practice(db, time.time(), quiz_mode=self.quiz_mode)
            if method == 'GET' and path == '/api/players':
                return dict(names=self.players,
                            packs={k: len(content.available(self.packs, k)) for k in KIDS}), None
            if method == 'GET' and path == '/api/packs':
                return practice.library(self.packs, choice(data.get('kid'), KIDS)), None
            if method == 'POST' and path == '/api/packs/answer':
                return practice.pack_answer(self.packs, data), None
            if method == 'GET' and path == '/api/profile':
                return practice.profile(choice(data.get('kid'), KIDS)), None
            if method == 'POST':
                if path in ('/api/quests/open', '/api/quests/title'):
                    return practice.quest_reward(data, opening=path == '/api/quests/open'), None
                if path == '/api/pop-quiz/use':
                    receipt = practice.use_pass(data, player=True)
                    return dict(receipt=receipt, profile=practice.profile(receipt['kid'])), None
                if path == '/api/redeem':
                    receipt = practice.redeem(data, player=True)
                    return dict(receipt=receipt, profile=practice.profile(data['kid'])), None
                if path == '/api/start':
                    return practice.start(data), None
                if path == '/api/first-moves':
                    return practice.play_first_moves(data), None
                if path == '/api/dictionary':
                    return practice.complete_dictionary_card(data), None
                if path == '/api/coach':
                    return practice.log_coach(data), None
                if path in ('/api/answer', '/api/finish', '/api/quit'):
                    return practice.submit(path.split('/')[-1], data), None
            if method == 'GET' and path == '/api/parent':
                action = 'dashboard'
            elif method == 'POST' and path.startswith('/api/parent/'):
                action = path[len('/api/parent/'):]
            else:
                raise Problem('Page not found.', 404)
            token = self.parents.authorize(action, data, token, time.monotonic())
            if action in ('logout', 'pin'):
                return dict(ok=True), token
            if action in ('login', 'dashboard'):
                return practice.dashboard(), token
            return practice.manage(action, data), token


def network(host, lan=None, name=None):
    ip = ipaddress.IPv4Address(host)
    if ip.is_loopback:
        return ipaddress.ip_network('127.0.0.0/8'), {host, 'localhost'}
    if not lan:
        raise ValueError('Supply --lan with the private subnet of the specified host.')
    subnet = ipaddress.IPv4Network(lan)
    if ip not in subnet or not any(subnet.subnet_of(net) for net in PRIVATE):
        raise ValueError('Host and network must belong to the same private IPv4 subnet.')
    names = {host}
    if name:
        name = name.lower().rstrip('.')
        if not re.fullmatch(r'[a-z0-9-]{1,63}\.local', name):
            raise ValueError('Use the Bonjour name, such as school.local.')
        names.add(name)
    return subnet, names


class Server(ThreadingHTTPServer):
    def __init__(self, address, site, lan=None, name=None):
        self.subnet, names = network(address[0], lan, name)
        self.site = site
        super().__init__(address, Handler)
        self.hosts = {f'{n}:{self.server_port}' for n in names}
        if self.server_port == 80:
            self.hosts.update(names)

    def verify_request(self, request, client_address):
        return ipaddress.ip_address(client_address[0]) in self.subnet


class Handler(BaseHTTPRequestHandler):
    timeout = 10
    server_version = 'Starlight'
    sys_version = ''

    def log_message(self, fmt, *args):
        # Request paths can contain a student's name. Do not keep an access log.
        pass

    def send(self, payload, content_type, status=200, token=None):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(payload)))
        self.send_header('Cache-Control', 'no-store' if content_type.startswith('application/json') else 'no-cache')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Referrer-Policy', 'no-referrer')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; "
                         "base-uri 'none'; form-action 'self'")
        if token is not None:
            self.send_header('Set-Cookie', f'{COOKIE}={token}; Path=/api/parent; HttpOnly; SameSite=Strict'
                             + ('' if token else '; Max-Age=0'))
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(payload)

    def respond(self, data, status=200, token=None):
        self.send(json.dumps(data, ensure_ascii=True).encode(), 'application/json; charset=utf-8', status, token)

    def static(self, path):
        require(self.command in ('GET', 'HEAD'), 'Page not found.', 404)
        try:
            filename = (PUBLIC / unquote(path[1:] or 'index.html')).resolve()
            require(PUBLIC in filename.parents and filename.is_file(), 'Page not found.', 404)
            content = filename.read_bytes()
        except (OSError, ValueError, RuntimeError):
            raise Problem('Page not found.', 404)
        mime = mimetypes.guess_type(str(filename))[0] or 'application/octet-stream'
        self.send(content, mime)

    def route(self):
        host = self.headers.get('Host', '').lower()
        require(len(self.headers.get_all('Host', [])) == 1 and host in self.server.hosts, 'Invalid host.', 403)
        origin = self.headers.get('Origin')
        require(origin is None or origin == 'http://' + host, 'Please open Starlight directly.', 403)
        require(not any(h in self.headers for h in ('Forwarded', 'X-Forwarded-For', 'X-Forwarded-Host')),
                'Please open Starlight directly.', 403)
        require(self.path.startswith('/') and not self.path.startswith('//'))
        url = urlsplit(self.path)
        if not url.path.startswith('/api/'):
            self.static(url.path)
            return
        if self.command == 'POST':
            require(not self.headers.get('Transfer-Encoding') and self.headers.get_content_type() == 'application/json',
                    'Send JSON.', 415)
            length = self.headers.get('Content-Length', '')
            require(re.fullmatch(r'[0-9]{1,5}', length) and 0 < int(length) <= 16384, 'Request too large.', 413)
            try:
                data = json.loads(self.rfile.read(int(length)).decode('utf-8'))
            except (ValueError, RecursionError):
                raise Problem('Invalid JSON.')
            require(isinstance(data, dict))
        else:
            data = {k: v[0] for k, v in parse_qs(url.query).items()}
        jar = cookies.SimpleCookie()
        try:
            jar.load(self.headers.get('Cookie', ''))
        except cookies.CookieError:
            pass
        token = jar[COOKIE].value if COOKIE in jar else None
        result, token = self.server.site.request(self.command, url.path, data, token)
        self.respond(result, token=token)

    def do_GET(self):
        try:
            self.route()
        except Problem as e:
            self.respond(dict(error=str(e)), e.status)
        except (ConnectionError, TimeoutError):
            pass
        except Exception as e:
            print(f'Could not handle request ({type(e).__name__})', file=sys.stderr, flush=True)
            self.respond(dict(error='Could not save your work. Please try again.'), 500)

    do_POST = do_HEAD = do_GET


def main():
    parser = argparse.ArgumentParser(description='Run Starlight locally, or on one private home subnet.')
    parser.add_argument('--host', default='127.0.0.1', help='Bind to this exact IPv4 address')
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--lan', help='Private subnet required for LAN access, e.g. 192.168.1.0/24')
    parser.add_argument('--name', help='Optional Bonjour name, e.g. school.local')
    parser.add_argument('--packs', type=Path, default=content.ROOT, help='Folder of JSON lesson packs')
    parser.add_argument('--data-dir', type=Path, default=ROOT / 'data')
    parser.add_argument('--quiz-mode', choices=QUIZ_OPTIONS, default='challenge',
                        help='Weekly game time quiz with unlimited retries (challenge), guided retries, or off')
    args = parser.parse_args()
    os.umask(0o077)
    try:
        network(args.host, args.lan, args.name)
        site = Site(args.data_dir, packs_dir=args.packs, quiz_mode=args.quiz_mode)
        with Server((args.host, args.port), site, args.lan, args.name) as server:
            print(f'Starlight listening at http://{args.host}:{server.server_port}/', flush=True)
            print(f'Parent PIN is in {site.parents.path}', flush=True)
            server.serve_forever()
    except (ValueError, OSError, OverflowError, sqlite3.Error) as e:
        parser.error(str(e))
    except KeyboardInterrupt:
        pass


if __name__ == '__main__':
    main()
