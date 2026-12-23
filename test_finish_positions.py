"""Check the review boards and their explanations against the chess engine."""

import unittest

import chess_rules
from finish_positions import FINISH


def square(name):
    return ord(name[0]) - ord("a"), int(name[1]) - 1


def position(puzzle):
    board = {square(s): p for s, p in puzzle["pieces"].items()}
    return chess_rules._Position(board, puzzle["pieces"][puzzle["origin"]].isupper(), frozenset())


def outcomes(puzzle):
    moves = {end: pos for (_, end, _), pos in position(puzzle).legal(square(puzzle["origin"]))}
    return {dest: moves[square(dest)] for dest in puzzle["options"]}


def replies(pos):
    return {end for (_, end, _), _ in pos.legal()}


class FinishPositionsTests(unittest.TestCase):
    def test_all_choices_are_playable(self):
        self.assertEqual(set(FINISH), {"bear", "fox"})
        for kid, puzzles in FINISH.items():
            self.assertEqual(len(puzzles), 4)
            for puzzle in puzzles:
                with self.subTest(kid=kid, title=puzzle["title"]):
                    p = position(puzzle)
                    self.assertFalse(p.in_check(not p.white))
                    self.assertFalse(p.in_check(p.white))
                    self.assertIn(len(puzzle["options"]), [2] if kid == "bear" else [2, 3])
                    self.assertIn(puzzle["answer"], outcomes(puzzle))

    def test_only_the_answer_mates_in_the_opening_and_final_puzzles(self):
        for kid, puzzles in FINISH.items():
            for puzzle in (puzzles[0], puzzles[3]):
                with self.subTest(kid=kid, title=puzzle["title"]):
                    mates = [move for move, p in outcomes(puzzle).items()
                             if p.in_check(p.white) and not replies(p)]
                    self.assertEqual(mates, [puzzle["answer"]])

    def test_only_one_choice_prevents_stalemate(self):
        for kid, escape in [("fox", "g5"), ("bear", "h7")]:
            puzzle = FINISH[kid][1]
            for move, p in outcomes(puzzle).items():
                with self.subTest(kid=kid, move=move):
                    self.assertFalse(p.in_check(p.white))
                    self.assertEqual(replies(p), {square(escape)} if move == puzzle["answer"] else set())

    def test_only_one_check_preserves_the_last_piece(self):
        for kid, puzzles in FINISH.items():
            puzzle = puzzles[2]
            for move, p in outcomes(puzzle).items():
                with self.subTest(kid=kid, move=move):
                    self.assertTrue(p.in_check(p.white))
                    self.assertTrue(replies(p))
                    can_draw = any(q.insufficient() for _, q in p.legal())
                    self.assertEqual(can_draw, move != puzzle["answer"])

    def test_personal_endings(self):
        for kid, source, stale in [("bear", "Game 10 · Move 51", "e4"), ("fox", "Game 8 · Move 69", "e5")]:
            puzzle = FINISH[kid][3]
            self.assertEqual(puzzle["source"], source)
            self.assertEqual(position(puzzle).white, kid == "fox")
            p = outcomes(puzzle)[stale]
            self.assertFalse(p.in_check(p.white))
            self.assertFalse(replies(p))
        self.assertEqual(replies(outcomes(FINISH["fox"][3])["f4"]), {square("d4"), square("f2")})
