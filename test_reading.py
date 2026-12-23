"""Check passage integrity, reading rounds and adaptive retries without a server."""
import random
import unittest
from copy import deepcopy

import reading


class ReadingTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(13)

    def test_bank_and_public_passages(self):
        self.assertGreaterEqual(len(reading.STORIES), 16)
        self.assertEqual(len({s["title"] for s in reading.STORIES}), len(reading.STORIES))
        for story in reading.STORIES[:2]:
            tokens = " ".join(story["lines"]).lower().translate(str.maketrans("", "", ".!?")).split()
            self.assertTrue(all("oo" in w and w in tokens for w in story["words"]))
        for level, story in enumerate(reading.STORIES, 1):
            with self.subTest(level=level):
                count = len(story["_checks"])
                self.assertGreaterEqual(count, 6)
                batch = reading.questions(level, [], count)
                self.assertEqual(len({q["prompt"] for q in batch}), count)
                for q in batch:
                    self.assertEqual((q["kind"], q["level"], q["skill"]),
                                     ("reading", level, story["skill"]))
                    self.assertEqual(q["story"], {k: story[k] for k in ("title", "words", "lines")})
                    self.assertEqual(q["guided"], level <= 10)
                    choices = 2 if q["guided"] else 3
                    self.assertEqual(len(q["choices"]), choices)
                    self.assertEqual(len(set(q["choices"])), choices)
                    self.assertIn(q["answer"], q["choices"])
                    self.assertNotIn(q["answer"].casefold(), q["hint"].casefold())
                    self.assertIn(q["evidence"], range(len(story["lines"])))
                    if q["findLine"]:
                        self.assertEqual(q["answer"], story["lines"][q["evidence"]])
                        self.assertTrue(set(q["choices"]) <= set(story["lines"]))
                batch[0]["story"]["lines"].clear()
                batch[0]["story"]["words"].clear()
                self.assertTrue(story["lines"] and story["words"])
                self.assertTrue(batch[1]["story"]["lines"] and batch[1]["story"]["words"])

    def test_five_distinct_checks_with_varied_skills_and_choices(self):
        for level, story in enumerate(reading.STORIES, 1):
            focuses = {c.prompt: c.focus for c in story["_checks"]}
            sets, positions = set(), set()
            for _ in range(40):
                batch = reading.questions(level, [], 5)
                self.assertEqual(len(batch), 5)
                self.assertEqual(len({q["prompt"] for q in batch}), 5)
                self.assertEqual(len({q["evidence"] for q in batch}), 5)
                skills = {focuses[q["prompt"]] for q in batch}
                self.assertIn("detail", skills)
                if level <= 8:
                    self.assertEqual([focuses[q["prompt"]] for q in batch], ["detail"] * 4 + ["line"])
                    details = [q["evidence"] for q in batch[:-1]]
                    self.assertEqual(details, sorted(details))
                else:
                    self.assertTrue(skills & {"order", "why"})
                self.assertTrue(any(q["findLine"] for q in batch))
                sets.add(frozenset(q["prompt"] for q in batch))
                positions.update(q["choices"].index(q["answer"]) for q in batch)
            self.assertGreater(len(sets), 1)
            self.assertEqual(positions, {0, 1} if level <= 10 else {0, 1, 2})

    def test_short_stories_and_retries_keep_the_same_support(self):
        for level, story in enumerate(reading.STORIES[:8], 1):
            with self.subTest(level=level):
                self.assertLessEqual(len(story["lines"]), 6)
                self.assertLessEqual(max(len(line.split()) for line in story["lines"]), 8)
                bank = reading.questions(level, [], len(story["_checks"]))
                self.assertLessEqual(max(len(q["prompt"].split()) for q in bank), 10)
                missed = [dict(question=q, correct=False) for q in bank if q["findLine"]]
                old = dict(kind="reading", level=level, prompt="Which line tells where Gus found his socks?")
                batch = reading.questions(level, [dict(question=old, correct=False)] * 5 + missed, 5)
                self.assertEqual([q["findLine"] for q in batch], [False] * 4 + [True])
                self.assertNotIn(old["prompt"], [q["prompt"] for q in batch])
                self.assertTrue(all(len(q["choices"]) == 2 for q in batch))

    def test_misses_retry_with_current_text_until_two_clean_answers(self):
        for level, story in enumerate(reading.STORIES, 1):
            for q in reading.questions(level, [], len(story["_checks"])):
                stale = deepcopy(q)
                stale["answer"] = "Old answer"
                stale["story"]["lines"] = ["Old text"]
                missed = dict(question=stale, correct=False)
                clean = dict(question=q, correct=True)
                for history in ([missed], [clean, missed, missed]):
                    batch = reading.questions(level, history, 5)
                    retry = next(item for item in batch if item["prompt"] == q["prompt"])
                    self.assertEqual(retry["answer"], q["answer"])
                    self.assertEqual(retry["story"], q["story"])
                    self.assertEqual(len({item["prompt"] for item in batch}), 5)
                    self.assertTrue(any(item["findLine"] for item in batch))
                # After two successes this prompt no longer outranks unseen ones.
                fresh = reading.questions(level, [clean, clean, missed, missed], 1)
                self.assertNotEqual(fresh[0]["prompt"], q["prompt"])

    def test_level_bounds_and_counts(self):
        for level in (0, len(reading.STORIES) + 1):
            with self.assertRaises(ValueError):
                reading.questions(level, [], 5)
        for count in (0, 1, 2, 5, 6, 20):
            self.assertEqual(len(reading.questions(1, [], count)), count)


if __name__ == "__main__":
    unittest.main()
