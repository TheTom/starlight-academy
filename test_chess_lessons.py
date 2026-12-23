"""Check the lesson plans, public diagrams, shuffled cards and adaptive review."""
import random
import unittest
from copy import deepcopy

import chess_lessons as chess


class ChessLessonsTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(41)

    def check_diagram(self, image):
        board = image["board"]
        self.assertTrue(board)
        for square, piece in board.items():
            self.assertRegex(square, "^[a-h][1-8]$")
            self.assertRegex(piece, "^[KQRBNPkqrbnp]$")
        if "from" in image:
            start = image["from"]
            self.assertIn(start, board)
            for end in image.get("choices", [image.get("to")]):
                self.assertRegex(end, "^[a-h][1-8]$")
                self.assertNotEqual(start, end)
            end = image.get("to") or image["answer"]
            if end in board:
                self.assertNotEqual(board[end].isupper(), board[start].isupper())
                self.assertNotEqual(board[end].upper(), "K")

    def test_courses_teach_then_check_each_piece(self):
        for kid, size in (("bear", 16), ("fox", 28)):
            course = chess.levels(kid)
            self.assertEqual([s["id"] for s in course], list(range(1, size + 1)))
            self.assertEqual(len({s["title"] for s in course}), size)
            named, moved = set(), set()
            for level in course:
                self.assertEqual(set(level), {"id", "skill", "title", "lesson", "demo"})
                self.assertTrue(level["lesson"] and level["skill"])
                self.check_diagram(level["demo"])
                for q in chess.questions(kid, level["id"], [], 5):
                    if "piece" in q:
                        named.add(q["piece"].upper())
                    if "from" in q:
                        moved.add(q["board"][q["from"]].upper())
            self.assertEqual(named, set("KQRBNP"))
            self.assertEqual(moved, named)
            self.assertIn("checkmate", " ".join(s["lesson"] for s in course[:4]))
            self.assertIn("stalemate", course[11]["lesson"])
            self.assertEqual([s["demo"]["special"] for s in course[12:15]],
                             ["promotion", "castle", "pass"])
        self.assertEqual(chess.levels("bear")[0]["demo"]["board"], {"c3": "R"})
        self.assertEqual(len(chess.levels("fox")[0]["demo"]["board"]), 32)

    def test_fox_strategy_follows_the_original_course(self):
        for kid in ("fox", "bear"):
            self.assertEqual(chess.levels(kid)[15]["title"], "Ready to play")
        strategy = chess.levels("fox")[16:]
        self.assertEqual(len({lesson["skill"] for lesson in strategy}), 12)
        for lesson in strategy:
            with self.subTest(level=lesson["id"]):
                deck = chess.questions("fox", lesson["id"], [], 5)
                self.assertEqual(len({q["prompt"] for q in deck}), 5)
                moves = [q for q in deck if "from" in q]
                self.assertGreaterEqual(len(moves), 2)
                self.assertIn("to", lesson["demo"])
                for diagram in [lesson["demo"], *moves]:
                    board = diagram["board"]
                    self.assertTrue(board[diagram["from"]].isupper())
                    for king in "Kk":
                        self.assertEqual(list(board.values()).count(king), 1)
                    for end in diagram.get("choices", [diagram.get("to")]):
                        if end in board:
                            self.assertIn(board[end], "qrbnp")

    def test_every_card_and_choice(self):
        for kid, lessons in chess._COURSES.items():
            for level, lesson in enumerate(lessons, 1):
                with self.subTest(kid=kid, level=level):
                    size = len(lesson["cards"])
                    self.assertGreaterEqual(size, 5)
                    deck = chess.questions(kid, level, [], size)
                    self.assertEqual(len({q["prompt"] for q in deck}), size)
                    for q in deck:
                        self.assertEqual((q["kind"], q["level"], q["skill"]),
                                         ("chess", level, lesson["skill"]))
                        self.assertTrue(q["hint"] and q["explain"] and q["prompt"])
                        options = q["choices"]
                        self.assertIn(len(options), [2] if kid == "bear" else [2, 3])
                        self.assertEqual(len(set(options)), len(options))
                        self.assertTrue(all(isinstance(s, str) and s for s in options))
                        self.assertIn(q["answer"], options)
                        if "board" in q:
                            self.check_diagram(q)
                        if q.get("symbols"):
                            self.assertEqual(q["prompt"], "Tap the " + chess._NAMES[q["answer"].upper()].lower() + ".")
                            self.assertTrue(all(p.upper() in chess._NAMES for p in options))

    def test_buttons_shuffle_on_replay(self):
        for kid, positions in (("bear", {0, 1}), ("fox", {0, 1, 2})):
            cards = [chess.questions(kid, 1, [], 1)[0] for _ in range(40)]
            self.assertEqual({q["choices"].index(q["answer"]) for q in cards}, positions)

    def test_retry_uses_current_diagrams_and_retires_after_two_clean_recalls(self):
        for kid in ("bear", "fox"):
            level = 1 if kid == "bear" else 3
            question = next(q for q in chess.questions(kid, level, [], 5) if "from" in q)
            old = dict(question=deepcopy(question), correct=False)
            old["question"].update(board={}, answer="stale")
            clean = dict(question=question, correct=True)
            for history in ([old], [clean, old, old]):
                retry = chess.questions(kid, level, history, 5)
                self.assertEqual(retry[0]["board"], question["board"])
                self.assertEqual(retry[0]["answer"], question["answer"])
                self.assertEqual(len({q["prompt"] for q in retry}), 5)
            fresh = chess.questions(kid, level, [clean, clean, old, old], 1)
            self.assertNotEqual(fresh[0]["prompt"], question["prompt"])

    def test_copies_bounds_and_counts(self):
        chess.levels("bear")[0]["demo"]["board"].clear()
        self.assertTrue(chess.levels("bear")[0]["demo"]["board"])
        chess.questions("fox", 1, [], 1)[0]["choices"].clear()
        self.assertTrue(chess.questions("fox", 1, [], 1)[0]["choices"])
        for kid, level in (("bear", 0), ("bear", 17), ("fox", 0), ("fox", 29)):
            with self.assertRaises(ValueError):
                chess.questions(kid, level, [], 5)
        for count in (0, 1, 5, 7, 12):
            self.assertEqual(len(chess.questions("fox", 1, [], count)), count)


if __name__ == "__main__":
    unittest.main()
