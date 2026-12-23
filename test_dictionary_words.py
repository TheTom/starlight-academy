"""Check the server dictionary and the guide words used in Fox's lesson."""

import ast
from pathlib import Path
import string
import unittest


class DictionaryWordsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source = Path(__file__).parent / "public" / "dictionary-words.js"
        # The static array of string pairs is also a Python literal.
        data = source.read_text(encoding="utf-8").split("window.dictionaryPages =", 1)[1]
        cls.pages = ast.literal_eval(data.strip().rstrip(";"))

    def test_pages_and_definitions(self):
        self.assertEqual(len(self.pages), 32)
        for number, page in enumerate(self.pages, 1):
            with self.subTest(page=number):
                self.assertEqual(len(page), 4)
                for word, definition in page:
                    self.assertRegex(word, r"^[a-z]+\Z")
                    self.assertRegex(definition, r"^[A-Z].+\.\Z", word)

    def test_order_across_pages_and_alphabet_coverage(self):
        words = [word for page in self.pages for word, _ in page]
        for left, right in zip(words, words[1:]):
            self.assertLess(left, right)
        self.assertEqual({word[0] for word in words}, set(string.ascii_lowercase))

    def test_guide_word_example(self):
        guides = [(page[0][0], page[-1][0]) for page in self.pages[4:7]]
        self.assertEqual(guides, [("cabin", "cap"), ("car", "catch"), ("chair", "cup")])
        self.assertIn("cat", dict(self.pages[5]))


if __name__ == "__main__":
    unittest.main()
