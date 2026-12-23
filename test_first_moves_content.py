"""Check every board in Bear’s first chess lessons, including all safe escapes."""

import json
import random
import unittest
from unittest.mock import patch

import first_moves as moves


TILES = {f + r for f in "abcde" for r in "12345"}
BOARD = {f + r for f in "abcdefgh" for r in "12345678"}


def delta(a, b):
    return abs(ord(a[0]) - ord(b[0])), abs(int(a[1]) - int(b[1]))


def adjacent(a, b):
    return max(delta(a, b)) == 1


def queen_line(a, b):
    x, y = delta(a, b)
    return a != b and (not x or not y or x == y)


def solutions(task):
    """Check geometry independently of the stored answer."""
    board, start, lesson = task["board"], task["from"], task["lesson"]
    if lesson == "pawn":
        return {start[0] + str(int(start[1]) + 1)}
    if lesson == "escape":
        rook = next(s for s in board if board[s] == "r")
        enemy = next(s for s in board if board[s] == "k")
        return {s for s in BOARD if adjacent(start, s) and not adjacent(enemy, s)
                and s[0] != rook[0] and s[1] != rook[1]}
    if lesson == "mate":
        # Every mate here uses the queen protected by her king, right next
        # to the enemy king. Include all possible replies on the full board.
        queen = task["demo"]
        white = next(s for s in board if board[s] == "K")
        black = next(s for s in board if board[s] == "k")
        trapped = all(adjacent(white, s) or queen_line(queen, s)
                      for s in BOARD if adjacent(black, s))
        return {queen} if queen_line(start, queen) and adjacent(queen, black) and trapped else set()
    pawns = {s for s in board if board[s] == "p"}
    result = set()
    for s in pawns:
        x, y = delta(start, s)
        if {"rook": min(x, y) == 0, "bishop": x == y, "queen": queen_line(start, s),
            "king": adjacent(start, s), "knight": sorted([x, y]) == [1, 2],
            "capture": x == 1 and int(s[1]) == int(start[1]) + 1}[lesson]:
            result.add(s)
            if lesson == "king":
                for p in pawns - {s}:
                    if delta(p, s)[0] == 1 and int(p[1]) == int(s[1]) + 1:
                        result.remove(s)
                        break
    return result


class FirstMovesContentTests(unittest.TestCase):
    def test_empty_board_accepts_any_legal_move_and_changes_the_next_task(self):
        for lesson in ("rook", "bishop", "queen", "king", "knight"):
            for position, answers in moves._EXAMPLES[lesson]:
                with patch.object(moves, "_EXAMPLES", {lesson: [(position, answers)]}):
                    task = moves.new_task(lesson, opening=True)
                start = task["from"]
                self.assertEqual(list(task["board"]), [start])
                for end in TILES:
                    x, y = delta(start, end)
                    legal = start != end and {
                        "rook": x*y == 0, "bishop": x == y, "queen": queen_line(start, end),
                        "king": adjacent(start, end), "knight": x*y == 2
                    }[lesson]
                    self.assertEqual(moves.grade(task, end)["correct"], legal)
                    if legal:
                        follow = moves.new_task(lesson, task, played=end)
                        self.assertNotEqual(follow["from"], start)
                        self.assertNotEqual(follow["demo"], end)
                        self.assertFalse(follow["free"])
                        if lesson == "queen":
                            self.assertNotEqual(x == y, 0 not in delta(follow["from"], follow["demo"]))

    def test_every_position_and_followup(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(19)
        for lesson, examples in moves._EXAMPLES.items():
            for position, answers in examples:
                with self.subTest(lesson=lesson, position=position):
                    with patch.object(moves, "_EXAMPLES", {lesson: [(position, answers)]}):
                        task = moves.new_task(lesson)
                    self.assertEqual(task, json.loads(json.dumps(task)))
                    self.assertTrue(task["cue"] and task["prompt"])
                    self.assertTrue(task["board"].keys() <= TILES)
                    self.assertEqual(len(task["board"]), len(position.split()))
                    self.assertTrue(task["board"][task["from"]].isupper())
                    expected = solutions(task)
                    self.assertIn(task["demo"], expected)
                    for square in TILES:
                        result = moves.grade(task, square)
                        self.assertTrue(result["feedback"])
                        self.assertEqual(result["correct"], square in expected, square)
                    nxt = moves.new_task(lesson, task)
                    self.assertNotEqual(task["id"], nxt["id"])
                    self.assertNotEqual(task["from"], nxt["from"])
                    self.assertTrue(expected.isdisjoint(solutions(nxt)))
                    if lesson == "queen":
                        self.assertNotEqual(0 in delta(task["from"], task["demo"]),
                                            0 in delta(nxt["from"], nxt["demo"]))


if __name__ == "__main__":
    unittest.main()
