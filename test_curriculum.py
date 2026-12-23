"""Exercise the public lesson contract, arithmetic, mixing and spaced review."""
import random
import re
import unittest
from unittest.mock import patch

import curriculum as c


class LessonTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(random.setstate, random.getstate())
        random.seed(1225)

    def test_lesson_contract(self):
        for kid in ("bear", "fox"):
            for subject in ("math", "typing"):
                track = c.levels(kid, subject)
                self.assertEqual([x["id"] for x in track], list(range(1, 91)))
                for level in track:
                    with self.subTest(kid=kid, subject=subject, title=level["title"]):
                        items = c.generate(kid, subject, "level", level["id"], [], 30)
                        self.assertEqual(len(items), 30)
                        self.assertEqual(len({c._fact(q) for q in items[:5]}), 5)
                        for q in items:
                            self.assertEqual(q["skill"], level["skill"])
                            self.assertEqual(q["level"], level["id"])
                            self.assertEqual(q["kind"], subject)
                            self.assertTrue(q["prompt"] and q["hint"])
                            if subject == "typing":
                                self.assertEqual(q["prompt"], q["answer"])
                                if kid == "bear" and level["id"] <= 30:
                                    self.assertRegex(q["answer"], r"^[a-z ]+$")
                                self.assertEqual(bool(q.get("caseSensitive")), any(ch.isupper() for ch in q["prompt"]))
                            elif kid == "bear" and q["level"] > 39:
                                self.check_bear_extension(q)
                            elif kid == "bear" and q["level"] > 30:
                                self.assertEqual(q["visual"]["type"], "workbook")
                                self.assertIn(q["answer"], q["choices"])
                                self.assertNotIn("drill", q)
                                if q["level"] != 39:
                                    self.assertEqual(q["visual"]["page"], q["level"] - 30)
                            elif q["level"] > 30:
                                self.check_extension(q)
                            else:
                                self.check_math(kid, q)

    def test_bear_typing_progression(self):
        seen = set()
        for level, (_, _, coach, tasks) in zip(c.levels("bear", "typing")[30:], c.BEAR_TYPING):
            self.assertEqual(level["topic"], "fluency")
            self.assertEqual(level["coach"], coach)
            self.assertEqual(len(level["samples"]), 2)
            self.assertTrue(all(0 < len(s) <= 17 for s in level["samples"]))
            prompts = tasks.split("|")
            self.assertGreaterEqual(len(set(prompts)), 6)
            self.assertTrue(seen.isdisjoint(prompts))
            for s in prompts:
                self.assertTrue(s.isascii() and s.strip() == s and "  " not in s)
                self.assertTrue(0 < len(s) <= 24)
                for ch in s:
                    self.assertTrue(c._key_tip(ch))
            seen.update(prompts)
        self.assertEqual(len(c.BEAR_TYPING), 60)
        self.assertLessEqual(set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,?!'"),
                             set("".join(seen)))

    def check_bear_extension(self, q):
        level, answer, prompt = q["level"], int(q["answer"]), q["prompt"]
        self.assertNotIn("drill", q)
        options = sorted(map(int, q["choices"]))
        self.assertEqual(len(options), 3)
        self.assertEqual(len(set(options)), 3)
        self.assertIn(q["answer"], q["choices"])
        limit = {75: 30, 76: 50, 77: 100}.get(level, 50 if 78 <= level <= 85 else 20)
        self.assertTrue(0 <= min(options) < max(options) <= limit)
        nums = list(map(int, re.findall(r"\d+", prompt)))
        visual = q.get("visual", {})
        kind = visual.get("type")
        if kind in ("bar", "bond"):
            sizes = [visual[k] for k in ("whole", "left", "right")]
            self.assertEqual(sizes.count(None), 1)
            whole, a, b = (n if n is not None else answer for n in sizes)
            self.assertEqual(a + b, whole)
        if kind == "trail":
            path = visual["values"]
            self.assertEqual(path.count(None), 1)
            self.assertEqual([n for n in path if n is not None], nums)
            filled = [n if n is not None else answer for n in path]
            step = {40: 1, 41: -1, 47: 1, 75: 2, 76: 5, 77: 10}[level]
            self.assertEqual({b-a for a, b in zip(filled, filled[1:])}, {step})
        elif kind == "bundles":
            n = visual["n"]
            self.assertEqual([n // 10, n % 10] if level == 78 else [n], nums)
            self.assertEqual({78: n, 79: n // 10, 80: n % 10}[level], answer)
        elif kind == "array":
            self.assertEqual(visual["rows"] * visual["cols"], nums[0] if level == 61 else answer)
            self.assertEqual(nums[0] * 2 if level != 61 else nums[0] // 2, answer)
        elif level == 48:
            self.assertEqual(answer, options[1])
        elif level == 62:
            self.assertEqual(visual["n"] + answer, 10)
        elif level == 81:
            self.assertEqual(answer, options[-1] if "biggest" in prompt else options[0])
        elif level == 82:
            self.assertEqual(answer, nums[0] + (1 if "after" in prompt else -1))
        elif level in (49, 50, 52) or level >= 86:
            a, b = nums
            self.assertEqual(answer, a+b if level == 86 or q.get("slot") == 0 else a-b)
        elif "=" in prompt:
            def value(expr):
                return sum(int(n) for n in expr.replace("− ", "-").replace("+", "").split())
            for equation in prompt.replace("?", str(answer)).split("."):
                lhs, rhs = equation.split("=")
                self.assertEqual(value(lhs), value(rhs))
        else:
            self.assertEqual(answer, nums[0]-nums[1] if "−" in prompt else sum(nums))

    def test_bear_extension_mix_and_review(self):
        math = c.levels("bear", "math")[39:]
        self.assertEqual(len({l["topic"] for l in math}), 51)
        for subject in ("typing", "math"):
            for mode in ("mix", "timed", "review"):
                pool = c.generate("bear", subject, mode, 80, [], 200)
                ids = {q["level"] for q in pool}
                self.assertTrue({1, 40, 78, 80}.issubset(ids))
                self.assertLessEqual(max(ids), 80)
            q = c.generate("bear", subject, "level", 77, [], 1)[0]
            misses = [dict(question=q, correct=False, at=0)] * 2
            review = c.generate("bear", subject, "review", 90, misses, 5)
            self.assertEqual(c._fact(review[0]), c._fact(q))
            self.assertEqual(review[1]["level"], 77)
            self.assertNotEqual(c._fact(review[1]), c._fact(q))

    def check_extension(self, q):
        """Calculate the answer from the visible prompt independently of its generator."""
        text = q["prompt"]
        numbers = list(map(int, re.findall(r"\d+", text)))
        a, b = numbers[:2]
        answer = int(q["answer"])
        self.assertTrue(0 <= answer <= 999)
        self.assertNotIn("drill", q)
        if re.fullmatch(r"\d+ [×÷+−] \d+", text):
            op = text.split()[1]
            if op == "÷":
                self.assertGreater(b, 0)
                self.assertEqual(a % b, 0)
            self.assertEqual(answer, {"×": a*b, "÷": a//(b or 1), "+": a+b, "−": a-b}[op])
        elif " = " in text:
            left, right = text.replace("?", str(answer)).split(" = ")
            def value(side):
                if side.isdigit():
                    return int(side)
                x, op, y = side.split()
                if op == "×":
                    return int(x) * int(y)
                self.assertEqual(op, "÷")
                self.assertEqual(int(x) % int(y), 0)
                return int(x) // int(y)
            self.assertEqual(value(left), value(right))
        elif " + " in text:
            self.assertEqual(answer, sum(numbers))
        elif ", ?" in text:
            self.assertEqual(numbers[2] - b, b - a)
            self.assertEqual(answer, numbers[2] + b - a)
        elif "more row" in text:
            self.assertEqual(answer, a*b + numbers[2]*numbers[3])
        elif "eggs" in text:
            self.assertEqual(answer, a % b if "left over" in text else a // b)
        elif "marbles" in text:
            self.assertEqual(answer, a*b + numbers[2])
        elif text.startswith("Set aside"):
            self.assertEqual(answer*numbers[2], b-a)
        elif "red and" in text:
            self.assertEqual(answer*numbers[2], a+b)
        elif text.startswith(("Share", "Pack")):
            self.assertEqual(answer*b, a)
        elif "garden" in text:
            self.assertEqual(answer, 2*(a+b))
        elif "centimeters" in text:
            self.assertEqual(answer, 100*a+b)
        elif text.startswith("I have 100"):
            self.assertEqual(answer, 100-b*numbers[2])
        else:
            self.assertRegex(text, r"each|times as many|square tiles")
            self.assertEqual(answer, a*b)
        v = q.get("visual", {})
        if v.get("type") == "array":
            self.assertTrue(1 <= v["rows"] <= 12 and 1 <= v["cols"] <= 12)
            self.assertEqual(v["rows"]*v["cols"], a*b if " = " in text else answer)
        if v.get("type") == "division":
            self.assertEqual(v, dict(type="division", a=a, b=b))
            self.assertEqual(answer*b, a)
        if "factors" in q:
            self.assertEqual([a, b], q["factors"])
            self.assertEqual(answer, a*b)

    def test_extended_math_scope_and_mixing(self):
        levels = c.levels("fox", "math")[30:]
        self.assertEqual(len({lesson["topic"] for lesson in levels}), 60)
        self.assertEqual(levels[0]["title"], "Equal groups")
        self.assertTrue({f"times{i}" for i in range(13)} <= {x["topic"] for x in levels})
        for lesson in levels:
            batch = c.generate("fox", "math", "level", lesson["id"], [], 100)
            self.assertGreaterEqual(len({x["prompt"] for x in batch}), 8)
            for q in batch:
                self.check_extension(q)
                if lesson["topic"].startswith("times"):
                    self.assertEqual(q["prompt"].split()[-1], lesson["topic"][5:])
        for mode in ("mix", "timed", "review"):
            for subject in ("math", "typing"):
                questions = c.generate("fox", subject, mode, 70, [], 200)
                ids = {q["level"] for q in questions if "level" in q}
                self.assertTrue(ids and 30 < max(ids) <= 70)
                if subject == "math" and mode == "timed":
                    self.assertTrue(all(re.fullmatch(r"\d+ [×÷+−] \d+", q["prompt"]) for q in questions))

    def test_related_facts_mixed_rounds_and_review(self):
        for n in (50, 69):
            questions = c.generate("fox", "math", "level", n, [], 5)
            numbers = [set(map(int, re.findall(r"\d+", q["prompt"]))) | {int(q["answer"])}
                       for q in questions]
            self.assertEqual(len(numbers[0]), 3)
            self.assertTrue(all(s == numbers[0] for s in numbers))
        batch = c.generate("fox", "math", "level", 70, [], 5)
        self.assertEqual({q["prompt"].split()[1] for q in batch}, set("×÷+−"))
        for subject in ("math", "typing"):
            q = c.generate("fox", subject, "level", 89, [], 1)[0]
            attempts = [dict(question=q, correct=False, at=0)] * 2
            review = c.generate("fox", subject, "review", 90, attempts, 5)
            self.assertEqual(review[0], q)
            self.assertEqual(review[1]["level"], 89)
            self.assertNotEqual(review[1]["prompt"], q["prompt"])

    def test_extended_typing_samples_and_keyboard(self):
        samples = set()
        for i, level in enumerate(c.levels("fox", "typing")[30:]):
            self.assertEqual(level["topic"], "fluency")
            self.assertTrue(level["coach"])
            self.assertTrue(all(0 < len(s) <= 17 for s in level["samples"]))
            prompts = c.EXTENDED_TYPING[i][-1].split("|")
            self.assertGreaterEqual(len(set(prompts)), 6)
            self.assertTrue(samples.isdisjoint(prompts))
            samples.update(prompts)
            for text in prompts:
                self.assertTrue(text.isascii() and text == text.strip() and "  " not in text)
                self.assertTrue((40 if i >= 40 else 1) <= len(text) <= 70)
                for ch in text:
                    self.assertTrue(c._key_tip(ch))
        for ch in '''"+=$():-'/''':
            q = next(s for s in samples if ch in s)
            history = [dict(question=dict(prompt=q, answer=q), missed={ch: 1})]
            task = c.generate("fox", "typing", "drill", 9, history, 1)[0]
            self.assertIn(ch, task["prompt"])
        lines = c.EXTENDED_TYPING[-1][-1].split("|")
        story = c.generate("fox", "typing", "level", 90, [], 5)
        positions = [lines.index(q["prompt"]) for q in story]
        self.assertEqual(positions, sorted(positions))

    def check_math(self, kid, q):
        prompt, answer = q["prompt"], int(q["answer"])
        self.assertTrue(0 <= answer <= (20 if kid == "bear" else 999))
        if kid == "bear":
            self.assertEqual(len(set(q["choices"])), 3)
            self.assertIn(q["answer"], q["choices"])
        v = q.get("visual", {})
        numbers = [int(n) for n in re.findall(r"\d+", prompt)]
        if v.get("type") == "count":
            self.assertEqual(answer, v["n"])
        elif v.get("type") in ("bar", "bond"):
            whole, left, right = (answer if v[k] is None else v[k] for k in ("whole", "left", "right"))
            self.assertEqual(whole, left + right)
            if v["type"] == "bar":
                self.assertEqual(numbers, [left, right] if "gets" in prompt else [whole, left])
        elif "biggest" in prompt or "smallest" in prompt:
            self.assertEqual(answer, (max if "biggest" in prompt else min)(map(int, q["choices"])))
        elif "digit" in prompt:
            places = {"ones": 1, "tens": 10, "hundreds": 100}
            self.assertEqual(answer, numbers[0] // places[prompt.split()[3]] % 10)
        elif "comes" in prompt:
            self.assertEqual(answer, numbers[0] + (1 if "after" in prompt else -1))
        elif "?" in prompt:
            self.assertEqual(numbers[0] + answer, numbers[1])
        else:
            a, b = numbers
            self.assertEqual(answer, a + b if "+" in prompt else a - b)
            if v:
                self.assertEqual([v["a"], v["b"]], [a, b])
                self.assertEqual(v["type"], "add" if "+" in prompt else "subtract")

    def test_beginner_practice_stays_within_unlocked_material(self):
        for kid, subject in (("bear", "math"), ("bear", "typing"), ("fox", "typing")):
            for mode in ("timed", "mix", "review"):
                batch = c.generate(kid, subject, mode, 3, [], 100)
                self.assertEqual({q["level"] for q in batch}, {1, 2, 3})
        batch = c.generate("bear", "math", "timed", 1, [], 100)
        blocks = {tuple(q["answer"] for q in batch[i:i + 5]) for i in range(0, 100, 5)}
        self.assertGreater(len(blocks), 1)
        self.assertTrue(all(set(block) == set("12345") for block in blocks))

    def test_drill_availability_and_unique_fact_sheets(self):
        self.assertEqual([d["id"] for d in c.drills("fox", "math")], list(range(1, 14)))
        self.assertEqual([d["id"] for d in c.drills("bear", "math")], list(range(1, 12)))
        with self.assertRaises(ValueError):
            c.generate("bear", "math", "drill", 12, [], 5)
        for drill in (1, 2):
            sheet = c.generate("fox", "math", "drill", drill, [], 64)
            self.assertEqual(len({q["prompt"] for q in sheet}), 64)
            for q in sheet:
                a, op, b = q["prompt"].split()
                self.assertEqual(op, "+" if drill == 1 else "−")
                self.assertTrue(0 <= int(b) <= 9)
                self.assertTrue(0 <= int(a) <= (9 if drill == 1 else 18))
                self.assertTrue(0 <= int(q["answer"]) <= (18 if drill == 1 else 9))
                self.check_math("fox", q)

    def test_bear_workbook_pictures_and_choices(self):
        items = {2: ("truck", "plane", "car"), 3: ("number",), 4: ("frog", "butterfly", "leaf"),
                 5: ("cube",), 6: ("caterpillar",), 7: ("bird", "crab", "snake"),
                 8: ("apple", "flower", "chick", "candy"), 10: ("dot",), 11: ("cube",)}
        drills = c.drills("bear", "math")
        for drill in range(1, 12):
            batch = c.generate("bear", "math", "drill", drill, [], 100)
            for start in range(0, 100, 5):
                group = batch[start:start + 5]
                self.assertEqual(len({c._fact(q) for q in group}), 5)
                if drill == 9:
                    self.assertEqual(len({q["visual"]["page"] for q in group}), 5)
            for q in batch:
                v, options = q["visual"], q["choices"]
                page, a = v["page"], v["a"]
                self.assertEqual((v["type"], q["kind"], q["drill"]), ("workbook", "math", drill))
                self.assertEqual(q["skill"], drills[page - 1]["skill"])
                self.assertTrue(q["prompt"] and q["hint"])
                if drill != 9:
                    self.assertEqual(page, drill)
                if page != 1:
                    self.assertIn(v["item"], items[page])
                self.assertEqual(len(options), 2 if page in (1, 4) else 3)
                self.assertEqual(len(set(options)), len(options))
                low, high = (0, 18) if page == 10 else (1, 20)
                self.assertTrue(all(n.isdigit() and low <= int(n) <= high for n in options))
                self.assertIn(q["answer"], options)
                if page in (1, 2, 3):
                    self.assertTrue(2 <= a <= 10)
                    if page == 1:
                        self.assertTrue(3 <= a <= 9)
                        self.assertIn((v["item"], v["other"]),
                                      (("butterfly", "caterpillar"), ("frog", "leaf"), ("egg", "chick")))
                    expected = a - 1
                elif page == 4:
                    b = v["b"]
                    self.assertTrue(2 <= a <= 10 and 2 <= b <= 10 and a != b)
                    self.assertEqual(options, [str(a), str(b)])
                    expected = max(a, b)
                elif page in (5, 6):
                    self.assertTrue((11 if page == 5 else 2) <= a <= 20)
                    expected = a
                elif page == 7:
                    self.assertTrue(a > 0 and v["b"] > 0 and a + v["b"] <= 10)
                    expected = a + v["b"]
                elif page in (10, 11):
                    allowed = range(10) if page == 10 else range(1, 11)
                    self.assertIn(a, allowed)
                    self.assertIn(v["b"], allowed)
                    expected = a + v["b"]
                else:
                    self.assertTrue(a == 10 and 1 <= v["b"] <= 9)
                    self.assertIn(v["missing"], ("whole", "part"))
                    expected = a + v["b"] if v["missing"] == "whole" else v["b"]
                self.assertEqual(q["answer"], str(expected))

    def test_picture_sums_mix_doubles_and_tens_with_new_pairs(self):
        for drill in (10, 11):
            history, seen = [], set()
            for _ in range(2):
                batch = c.generate("bear", "math", "drill", drill, history, 5)
                pairs = {(q["visual"]["a"], q["visual"]["b"]) for q in batch}
                self.assertEqual(len(pairs), 5)
                self.assertTrue(pairs - seen)
                seen.update(pairs)
                history = [dict(question=q, correct=True, at=0) for q in reversed(batch)] + history
            self.assertEqual(len(seen), 10)
            self.assertTrue(any(a == b for a, b in seen))
            self.assertTrue(any(a + b == 10 for a, b in seen))
            self.assertTrue(any(a == (0 if drill == 10 else 10) for a, b in seen))
            miss = dict(history[0], correct=False)
            retry = c.generate("bear", "math", "drill", drill, [miss, miss], 5)
            self.assertIn(miss["question"]["visual"], [q["visual"] for q in retry])
            for mode, lesson in (("level", 39), ("drill", 9)):
                original = c.generate("bear", "math", mode, lesson, [miss, miss], 5)
                self.assertTrue(all(1 <= q["visual"]["page"] <= 8 for q in original))
        empty = c._workbook(10, (0, 0))
        self.assertEqual(empty["answer"], "0")
        self.assertEqual(set(empty["choices"]), {"0", "1", "2"})

    def test_workbook_review_preserves_picture_and_targets_the_same_skill(self):
        for drill in range(1, 12):
            for missed in c.generate("bear", "math", "drill", drill, [], 5):
                history = [dict(question=missed, correct=False, at=1000)] * 2
                review = c.generate("bear", "math", "review", 1, history, 5)
                self.assertEqual(review[0]["visual"], missed["visual"])
                self.assertEqual(review[1]["visual"]["page"], missed["visual"]["page"])
                self.assertNotEqual(c._fact(review[1]), c._fact(missed))
                if missed["visual"]["page"] == 4:
                    self.assertEqual(review[0]["choices"], missed["choices"])
        # Same prompt and sum, different pictured addends.
        q = c.generate("bear", "math", "drill", 7, [], 1)[0]
        self.assertNotEqual(c._fact(dict(q, answer="5", visual=dict(q["visual"], a=2, b=3))),
                            c._fact(dict(q, answer="5", visual=dict(q["visual"], a=1, b=4))))

    def test_drill_answers_and_models(self):
        for drill in range(3, 14):
            with self.subTest(drill=drill):
                batch = c.generate("fox", "math", "drill", drill, [], 100)
                for q in batch:
                    self.assertEqual(q["drill"], drill)
                    a, b = map(int, re.findall(r"\d+", q["prompt"]))
                    if drill in (3, 4):
                        self.assertEqual(len(str(a)), drill - 1)
                        self.assertEqual(len(str(b)), drill - 1)
                        self.check_math("fox", q)
                    elif drill in (5, 6, 7, 8, 12):
                        self.assertEqual(q["visual"], dict(type="array", rows=a, cols=b))
                        self.assertEqual(q["answer"], str(a * b))
                        self.assertTrue(2 <= b <= 5 if drill == 12 else b == drill + 1)
                    elif drill == 9:
                        self.assertEqual(q["factors"], [a, b])
                        self.assertTrue(10 <= a <= 999 and 6 <= b <= 9)
                        self.assertEqual(q["answer"], str(a * b))
                    else:
                        self.assertEqual(q["visual"], dict(type="division", a=a, b=b))
                        self.assertTrue((2 if drill == 13 else 6) <= b <= 9)
                        quotient, rem = divmod(a, b)
                        if drill == 11:
                            self.assertEqual(q["answer"], f"{quotient}r{rem}")
                        else:
                            self.assertEqual(rem, 0)
                            self.assertEqual(q["answer"], str(quotient))
                if drill == 9:
                    self.assertTrue(any("each" in q["prompt"] for q in batch))
                if drill == 11:
                    self.assertTrue(any(q["answer"].endswith("r0") for q in batch))
                    self.assertTrue(any(q["answer"].startswith("10") for q in batch))

    def test_all_four_operations_with_an_extra_add_or_subtract(self):
        for mode in ("timed", "mix"):
            for frontier in (1, 20):
                batch = c.generate("fox", "math", mode, frontier, [], 200)
                for i in range(0, len(batch), 5):
                    ids = [q["drill"] for q in batch[i:i + 5]]
                    self.assertIn(1, ids)
                    self.assertIn(2, ids)
                    self.assertEqual(sum(d in (1, 2, 3, 4) for d in ids), 3)
                    self.assertEqual(sum(d in (5, 6, 7, 8, 9, 12) for d in ids), 1)
                    self.assertEqual(sum(d in (10, 11, 13) for d in ids), 1)
                    self.assertEqual(sum(d in (3, 4) for d in ids), int(mode == "mix"))
                harder = any(q["drill"] in (9, 10, 11) for q in batch)
                self.assertEqual(harder, mode == "mix" and frontier >= 13)

    def test_review_replays_misses_then_targets_the_same_skill(self):
        for drill in range(1, 14):
            wrong = c.generate("fox", "math", "drill", drill, [], 1)[0]
            history = [dict(question=wrong, correct=False, at=1000)]
            review = c.generate("fox", "math", "review", 1, history, 5)
            self.assertEqual(review[0], wrong)
            self.assertNotEqual(review[1]["prompt"], wrong["prompt"])
            self.assertEqual(review[1]["drill"], drill)
        key = c.generate("bear", "typing", "level", 3, [], 1)[0]
        history = [dict(question=key, correct=False, at=1000)]
        review = c.generate("bear", "typing", "review", 9, history, 5)
        self.assertEqual(review[0], key)
        self.assertEqual(review[1]["level"], 3)

    def test_persistent_misses_in_retry_mix_and_review(self):
        for kid, subject, level in (("bear", "math", 25), ("fox", "math", 35),
                                    ("bear", "typing", 20), ("fox", "typing", 50)):
            fact, other = c.generate(kid, subject, "level", level, [], 2)
            miss = dict(question=fact, correct=False, at=1000)
            clean = dict(miss, correct=True)
            history = [dict(miss, question=other), clean, miss, miss]
            self.assertEqual(c.recurring(history), [fact])
            self.assertEqual(c.recurring([clean] + history), [])
            review = c.generate(kid, subject, "review", level, history, 5)
            self.assertEqual(c._fact(review[0]), c._fact(fact))
            for mode in ("mix", "level"):
                batch = c.generate(kid, subject, mode, level, history, 5)
                self.assertIn(c._fact(fact), [c._fact(item) for item in batch])
                earlier = c.generate(kid, subject, mode, 1, history, 5)
                self.assertNotIn(level, [item.get("level") for item in earlier])
            self.assertNotIn(fact, c._review(history, 1)[0])

    def test_cumulative_lessons_keep_their_structure_on_retries(self):
        for q in c.generate("bear", "math", "level", 90, [], 5):
            history = [dict(question=q, correct=False, at=0)] * 2
            again = c.generate("bear", "math", "level", 90, history, 5)
            self.assertIn(q["prompt"], [item["prompt"] for item in again])
            self.assertEqual({item["slot"] for item in again}, set(range(5)))
        for n in (50, 69, 70, 90):
            for q in c.generate("fox", "math", "level", n, [], 5):
                history = [dict(question=q, correct=False, at=0)] * 2
                again = c.generate("fox", "math", "level", n, history, 5)
                self.assertIn(q["prompt"], [item["prompt"] for item in again])
                if n in (70, 90):
                    self.assertEqual({item["slot"] for item in again}, set(range(5)))
        q = c.generate("bear", "math", "level", 37, [], 1)[0]
        for mode, level in (("drill", 9), ("level", 39)):
            history = [dict(question=q, correct=False, at=0)] * 2
            again = c.generate("bear", "math", mode, level, history, 5)
            self.assertIn(q["visual"], [item["visual"] for item in again])
            self.assertEqual(len({item["visual"]["page"] for item in again}), 5)
            self.assertTrue(all(item[mode] == level for item in again))

    def test_keyboard_drills_keyboard_coverage_and_case(self):
        for kid in ("bear", "fox"):
            self.assertEqual([x["id"] for x in c.drills(kid, "typing")], list(range(1, 10)))
            for drill in range(1, 10):
                items = c.generate(kid, "typing", "drill", drill, [], 40)
                for q in items:
                    self.assertEqual(q["prompt"], q["answer"])
                    self.assertEqual(q["drill"], drill)
                    self.assertEqual(q.get("caseSensitive", False), drill in (4, 7, 8))
                    self.assertLessEqual(len(q["prompt"]), 30 if kid == "bear" else 70)
                if drill <= 4:
                    self.assertEqual(set("".join(q["prompt"] for q in items)), set(c.HUNTS[drill-1][3]))
        alphabet = c.generate("fox", "typing", "drill", 1, [], 5)
        self.assertEqual(sorted("".join(q["prompt"] for q in alphabet)), list("abcdefghijklmnopqrstuvwxyz"))
        bear = c.generate("bear", "typing", "drill", 1, [], 5)
        next_round = c.generate("bear", "typing", "drill", 1, [dict(question=q) for q in bear], 5)
        self.assertEqual(len({q["answer"] for q in bear + next_round}), 10)

    def test_specific_missed_keys_return_in_review_and_practice(self):
        for ch in ("a", " ", "?", "K"):
            q = dict(prompt="f" + ch + "j", kind="typing", level=1, answer="f" + ch + "j")
            history = [dict(question=q, correct=False, at=1000, missed={ch: 2})]
            review = c.generate("bear", "typing", "review", 1, history, 5)
            self.assertEqual(review[0], q)
            self.assertEqual(review[1]["drill"], 9)
            self.assertIn(ch, review[1]["prompt"])
            practice = c.generate("bear", "typing", "drill", 9, history, 5)
            for item in practice:
                self.assertIn(ch, item["prompt"])
                self.assertEqual(item.get("caseSensitive", False), ch.isupper())
            successes = [dict(question=q, correct=True, at=2000) for _ in range(80)]
            self.assertFalse(c._key_weights(successes + history))

    @patch("curriculum.time.time", return_value=10000)
    def test_spacing_increases_after_success(self, _clock):
        fact = c.generate("fox", "math", "level", 2, [], 1)[0]
        good = dict(question=fact, correct=True, at=8000)
        wrong = dict(question=fact, correct=False, at=6000)
        self.assertEqual(c._review([good, wrong], 2)[0], [fact])
        self.assertEqual(c._review([good, good, wrong], 2)[0], [])
        self.assertEqual(c._review([good], 1)[0], [])
        self.assertEqual(c._review([dict(good, at=9999), wrong], 2)[0], [])


if __name__ == "__main__":
    unittest.main()
