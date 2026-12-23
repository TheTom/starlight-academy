"""Exercise the server's move checks without a browser or a saved game."""

import unittest
from unittest.mock import patch

import chess_rules as rules


class ChessRulesTests(unittest.TestCase):
    def line(self, text, result=None):
        moves = text.split()
        for i, move in enumerate(moves):
            expected = result if i == len(moves) - 1 else None
            self.assertEqual(rules.after_move(moves[:i], move), expected, moves[:i + 1])

    def position(self, pieces, rights=(), **kwargs):
        board = {(ord(f) - ord("a"), int(r) - 1): p for p, f, r in pieces.split()}
        return patch.object(rules, "_INITIAL", rules._Position(board, True, frozenset(rights), **kwargs))

    def test_starting_moves_and_invalid_inputs(self):
        self.assertEqual(sum(1 for _, p in rules._INITIAL.legal() for _, q in p.legal()
                             for _ in q.legal()), 8902)
        for move in (None, 0, [], {}, "e2e4\n", "e2e4q", "E2E4", "e4", "i1a1", "a9a8",
                     "e2e2", "e2d3", "e7e5", "d3d4", "a1a5", "a1b1", "e1g1"):
            with self.subTest(move=move), self.assertRaises(ValueError):
                rules.after_move([], move)

    def test_checkmate_and_stalemate(self):
        self.line("f2f3 e7e5 g2g4 d8h4", "checkmate")
        self.line("e2e3 a7a5 d1h5 a8a6 h5a5 h7h5 a5c7 a6h6 h2h4 f7f6 "
                  "c7d7 e8f7 d7b7 d8d3 b7b8 d3h7 b8c8 f7g6 c8e6", "stalemate")

    def test_king_safety_and_castling(self):
        self.line("e2e4 e7e5 g1f3 g8f6 f1c4 f8c5 e1g1 e8g8 f1e1 f8e8")
        self.line("d2d4 d7d5 b1c3 b8c6 c1f4 c8f5 d1d2 d8d7 e1c1 e8c8")
        with self.position("Ke1 Re2 re8 ka8"):
            with self.assertRaises(ValueError):
                rules.after_move([], "e2a2")
        for attacker in ("re8", "rf8", "rg8"):
            with self.position("Ke1 Rh1 ka8 " + attacker, rights=[(7, 0)]):
                with self.assertRaises(ValueError):
                    rules.after_move([], "e1g1")
        with self.assertRaises(ValueError):
            rules.after_move("g1f3 a7a6 g2g3 a6a5 f1g2 a5a4 h1g1 a4a3 g1h1 b7b6".split(), "e1g1")

    def test_visiting_king_cannot_cancel_opponents_castling_rights(self):
        with self.position("Kb8 ke8 rh8", rights=[(7, 7)]):
            self.line("b8b7 e8g8")
        with self.position("Kh8 ke8 ra8", rights=[(0, 7)]):
            self.line("h8h7 e8c8")
        with self.position("Ke1 Ng1 Rh1 kb1", rights=[(7, 0)]):
            self.line("g1f3 b1b2 e1g1")

    def test_en_passant_once_only_and_cannot_expose_king(self):
        start = "e2e4 a7a6 e4e5 d7d5"
        self.line(start + " e5d6 c7d6")
        with self.assertRaises(ValueError):
            rules.after_move((start + " a2a3 a6a5").split(), "e5d6")
        with self.position("Ka5 Pb5 pc5 rh5 ka8", ep=(2, 5)):
            with self.assertRaises(ValueError):
                rules.after_move([], "b5c6")

    def test_promotion_choice_required_for_both_colors(self):
        start = "a2a4 h7h5 a4a5 h5h4 a5a6 h4h3 a6b7 h3g2"
        for piece in "qrbn":
            self.line(start + " b7a8" + piece + " g2h1" + piece)
        for wrong in ("b7a8", "b7a8Q", "b7a8p", "b7a8k"):
            with self.assertRaises(ValueError):
                rules.after_move(start.split(), wrong)

    def test_repetition_requires_matching_castling_and_en_passant_rights(self):
        cycle = "g1f3 g8f6 f3g1 f6g8 "
        self.line(cycle * 2, "repetition")
        self.line("h2h4 h7h5 " + "h1h3 h8h6 h3h1 h6h8 " * 2)
        self.line("e2e4 a7a6 e4e5 d7d5 " + cycle * 2)
        self.line("e2e4 e7e5 " + cycle * 2, "repetition")

    def test_insufficient_material(self):
        for extra, expected in (("", "material"), ("Ng1", "material"), ("Bc1", "material"),
                                ("Bc1 bf8", "material"), ("Bc1 bc8", None), ("Nb1 Ng1", None)):
            with self.position("Ke1 ke8 " + extra):
                self.assertEqual(rules.after_move([], "e1d1"), expected)

    def test_fifty_move_clock_and_resets(self):
        with self.position("Ke1 ke8 Pa2 Rh1 nh6", quiet=99):
            self.assertEqual(rules.after_move([], "e1d1"), "fifty")
            self.assertIsNone(rules.after_move([], "a2a3"))
            self.assertIsNone(rules.after_move([], "h1h6"))
