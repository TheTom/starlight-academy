"""Check the challenge book used by Dictionary Hunt lessons 6 through 9."""

import json
from pathlib import Path
import unittest


class ChallengeBookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).parent / "public" / "dictionary-advanced.js"
        script = path.read_text(encoding="utf-8")
        data = json.loads(script.split("window.dictionaryChallenge =", 1)[1].strip().rstrip(";"))
        cls.pages = data["pages"]
        cls.contexts = data["contexts"]

    def test_ordered_pages_and_examples(self):
        self.assertEqual(len(self.pages), 16)
        words = []
        for page in self.pages:
            self.assertEqual(len(page), 5)
            for word, *definitions in page:
                self.assertRegex(word, "^[a-z]+$")
                self.assertIn(len(definitions), (1, 3))
                self.assertEqual(len(definitions), len(set(definitions)))
                self.assertTrue(all(d.endswith(".") for d in definitions))
                words.append(word)
        self.assertEqual(words, sorted(set(words)))
        self.assertEqual(self.pages[0][-1][0], "care")
        self.assertEqual(self.pages[1][0][0], "careful")
        self.assertEqual(self.pages[7][0][0], "flow")
        self.assertEqual(self.pages[6][-1][0], "flour")

    def test_every_section_has_close_neighbors_and_context_puzzles(self):
        targets = set()
        for start in range(0, 16, 4):
            entries = [row for page in self.pages[start:start + 4] for row in page]
            self.assertEqual(len({word[:2] for word, *_ in entries}), 1)
            words = [word for word, *defs in entries if len(defs) > 1]
            self.assertGreaterEqual(len(words), 2)
            targets.update(words)
            for word in words:
                self.assertGreaterEqual(len(self.contexts[word]), 2)
                for sentence, answer, clue in self.contexts[word]:
                    with self.subTest(word=word, sentence=sentence):
                        self.assertRegex(sentence, rf"\b{word}\b")
                        self.assertIn(answer, (0, 1, 2))
                        self.assertTrue(clue.strip())
        self.assertEqual(set(self.contexts), targets)
