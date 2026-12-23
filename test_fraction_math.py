"""Check the mathematics from the diagrams, as a learner sees it."""
import json
import random
import re
import unittest
from copy import deepcopy
from fractions import Fraction

import fraction_math as lessons


class FractionTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(2147)

    def test_graded_diagrams(self):
        self.assertEqual([s["id"] for s in lessons.LESSONS], list(range(1, 31)))
        self.assertEqual(len({s["topic"] for s in lessons.LESSONS}), 30)
        for lesson in lessons.LESSONS:
            level = lesson["id"]
            with self.subTest(lesson=lesson["topic"]):
                batch = lessons.questions(level, [], 100)
                self.assertEqual(len(batch), 100)
                for start in range(0, 100, 5):
                    group = batch[start:start + 5]
                    self.assertEqual(len({json.dumps(q["visual"], sort_keys=True) for q in group}), 5)
                    self.assertEqual(len({(q["prompt"], q["answer"]) for q in group}), 5)
                    if level == 30:
                        self.assertEqual({"left" in q["prompt"] for q in group}, {True, False})
                for q in batch:
                    self.assertEqual((q["kind"], q["level"], q["skill"]),
                                     ("fractions", level, lesson["skill"]))
                    self.assertTrue(q["hint"] and q["prompt"])
                    self.assertEqual(len(q["choices"]), 3)
                    self.assertEqual(len(set(q["choices"])), 3)
                    self.assertIn(q["answer"], q["choices"])
                    self.assertTrue(all(isinstance(s, str) and s for s in q["choices"]))
                    self.check_answer(q)

    def check_answer(self, q):
        level, visual = q["level"], q["visual"]
        self.assertEqual(visual["type"], "fraction")
        model, parts, labels = visual["model"], visual["parts"], visual["labels"]
        self.assertIn(model, ("pie", "bar", "line", "wall", "bottle"))
        self.assertEqual(len(parts), len(labels))
        self.assertTrue(1 <= len(parts) <= (4 if model == "wall" else 3))
        for a, b in parts:
            self.assertTrue(2 <= b <= 12)
            self.assertTrue(0 <= a <= (2 * b if model in ("line", "bar") else b))
        answer, prompt, choices = q["answer"], q["prompt"], q["choices"]
        values = [Fraction(*p) for p in parts]
        n, d = parts[0]
        if level in (21, 22, 24, 28, 29, 30):
            denominators = {p[1] for p in parts}
            self.assertEqual(len(denominators), 2)
            self.assertEqual(max(denominators) % min(denominators), 0)
            self.assertTrue(all(0 < x < 1 for x in values))
        if level >= 19:
            # An omitted caption changes the width of a bar or line on the page.
            self.assertTrue(all(labels))
            for choice in choices:
                self.assertTrue(all(2 <= int(b) <= 12 for b in re.findall(r"/([0-9]+)", choice)))
        if level in (1, 2, 5, 7):
            self.assertEqual(labels, [""])
            self.assertEqual(answer, f"{n}/{d}")
            if level == 1:
                self.assertEqual((model, n), ("pie", 1))
                self.assertTrue(prompt.startswith(f"{d} friends"))
            if level == 5:
                self.assertEqual(model, "line")
            self.assertEqual(n > d, level == 7)
        elif level == 3:
            self.assertEqual((n, model), (0, "bar"))
            target, sections = map(int, re.findall(r"[0-9]+", prompt))
            self.assertEqual((int(answer), d), (target, sections))
        elif level == 4:
            self.assertIn(f"{n}/{d}", prompt)
            self.assertEqual(int(answer), d if "denominator" in prompt else n)
        elif level == 6:
            self.assertEqual(Fraction(answer) + values[0], 1)
        elif level in (8, 10, 12, 14, 21):
            self.assertEqual(set(choices), {"<", "=", ">"})
            first, second = values
            self.assertTrue({"<": first < second, "=": first == second, ">": first > second}[answer])
            self.assertTrue(all(label in prompt for label in labels))
            if level == 8:
                self.assertEqual(parts[1][1], d)
            if level == 10:
                self.assertEqual(model, "bottle")
                self.assertIn(1, values)
            if level == 12:
                self.assertEqual(parts[1][0], n)
                self.assertEqual(model, "line")
            if level == 14:
                self.assertIn(second, (Fraction(1, 2), Fraction(1)))
            if level == 21:
                self.assertEqual(model, "line")
                self.assertEqual(list(map(Fraction, labels)), values)
        elif level in (9, 13, 22):
            if level == 22:
                self.assertEqual(len(set(values)), 3)
                self.assertEqual(list(map(Fraction, labels)), values)
            else:
                self.assertEqual(len({p[1 if level == 9 else 0] for p in parts}), 1)
            ordered = sorted(values, reverse="from greatest" in prompt)
            for option in choices:
                self.assertCountEqual(option.split(", "), labels)
                self.assertEqual([Fraction(s) for s in option.split(", ")] == ordered, option == answer)
        elif level == 11:
            self.assertEqual(model, "bottle")
            self.assertTrue(all(a == n for a, _ in parts))
            self.assertCountEqual(choices, labels)
            self.assertEqual(Fraction(answer), (max if "most" in prompt else min)(values))
        elif level == 15:
            first, last = values
            self.assertEqual([s for s in choices if first < Fraction(s) < last], [answer])
        elif level == 16:
            self.assertEqual(parts[1][1], d)
            self.assertEqual(Fraction(answer), values[0] - values[1])
        elif level in (17, 18, 19):
            self.assertEqual(model, "wall")
            self.assertEqual(labels.count("?"), 1)
            self.assertEqual(len(set(values)), 1)
            missing = labels.index("?")
            self.assertEqual(tuple(map(int, answer.split("/"))), tuple(parts[missing]))
            self.assertTrue(all(s.endswith("/" + str(parts[missing][1])) for s in choices))
            if level == 19:
                self.assertCountEqual([p[1] for p in parts], [5, 10])
                self.assertEqual(labels, [f"{n}/{d}", "?"])
                self.assertIn(f"denominator {parts[missing][1]}", prompt)
                self.assertIn(labels[0], prompt)
        elif level == 20:
            self.assertEqual(model, "bar")
            self.assertEqual(labels, [f"{n}/{d}", "?"])
            self.assertIn(labels[0], prompt)
            self.assertLess(parts[1][1], d)
            self.assertEqual(parts[1], [values[0].numerator, values[0].denominator])
            self.assertEqual(answer, str(values[0]))
            self.assertTrue(all(str(Fraction(s)) == s for s in choices))
        elif level == 24:
            self.assertEqual(model, "bar")
            self.assertEqual(values[0], values[1])
            self.assertLess(d, parts[1][1])
            self.assertIn(f"denominator {parts[1][1]}", prompt)
            self.assertIn(f"{n}/{d}", prompt)
            self.assertTrue(all(s.endswith(f"/{parts[1][1]}") for s in choices))
            self.assertEqual(Fraction(answer) + values[0], 1)
        elif level in (26, 27):
            self.assertIn(model, ("bar", "line"))
            self.assertTrue(1 < values[0] < 2)
            self.assertIn(labels[0], prompt)
            self.assertIn(f"Keep {d} as the denominator", prompt)
            self.assertEqual(labels, [f"{n}/{d}" if level == 26 else f"1 {n-d}/{d}"])
            for choice in choices:
                self.assertEqual(choice.startswith("1 "), level == 26)
                self.assertTrue(choice.endswith(f"/{d}"))
                value = sum(map(Fraction, choice.split()))
                self.assertTrue(1 < value < 2)
                self.assertEqual(value == values[0], choice == answer)
        elif level in (23, 25, 28, 29, 30):
            if level in (23, 25):
                self.assertEqual(parts[1][1], d)
                self.assertTrue(all(0 < x < 1 for x in values))
            operands = [f"{a}/{b}" for a, b in parts]
            self.assertEqual(re.findall(r"[0-9]+/[0-9]+", prompt), operands)
            self.assertEqual([s.split()[-1] for s in labels], operands)
            if level == 30:
                self.assertNotEqual("in all" in prompt, "left" in prompt)
                adding = "in all" in prompt
            else:
                adding = level != 29
                self.assertIn(" + " if adding else " − ", prompt)
            expected = sum(values) if adding else values[0] - values[1]
            self.assertTrue(1 < expected < 2 if level == 25 else 0 < expected <= 1)
            self.assertEqual(Fraction(answer), expected)
            self.assertTrue(all(s.endswith(f"/{max(d, parts[1][1])}") for s in choices))
        else:
            self.fail(f"No fraction check for level {level}")
        if level not in (8, 9, 10, 12, 13, 14, 21, 22):
            self.assertEqual(len({sum(map(Fraction, s.split())) for s in choices}), 3)

    def test_first_visit_examples(self):
        examples = {
            8: [[[1, 5], [2, 5]], [[4, 5], [7, 5]]],
            10: [[[10, 10], [7, 10]]],
            11: [[[3, 5], [3, 10], [3, 8]]],
            17: [[[1, 2], [3, 6], [6, 12]], [[1, 4], [2, 8], [3, 12]]],
            18: [[[2, 3], [4, 6], [6, 9], [8, 12]]],
            19: [[[3, 5], [6, 10]]],
        }
        for level, expected in examples.items():
            diagrams = [q["visual"]["parts"] for q in lessons.questions(level, [], 5)]
            for picture in expected:
                self.assertIn(picture, diagrams)

    def test_save_and_replay(self):
        for level in range(1, 31):
            prompt = lessons.questions(level, [], 1)[0]
            self.assertEqual(json.loads(json.dumps(prompt)), prompt)
            miss = dict(question=prompt, correct=False, at=0)
            history = [miss, miss]
            before = deepcopy(history)
            batch = lessons.questions(level, history, 5)
            self.assertEqual(history, before)
            self.assertIn(prompt["visual"], [q["visual"] for q in batch])
            self.assertEqual(len({(q["prompt"], q["answer"]) for q in batch}), 5)
            other = level % 30 + 1
            self.assertTrue(all(q["level"] == other for q in lessons.questions(other, history, 7)))
        for bad_id in (0, 31):
            with self.assertRaises(ValueError):
                lessons.questions(bad_id, [], 5)
