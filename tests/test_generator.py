import unittest

from envforge.questions.difficulty import bucket
from envforge.questions.generator import GenConfig, QuestionGenerator
from envforge.questions.verifier import numeric_keywords, verify_batch
from tests.fixtures import build


class TestGenerator(unittest.TestCase):
    def test_generates(self):
        _, idx, _ = build()
        qs = QuestionGenerator(idx, GenConfig(n=10)).generate()
        self.assertEqual(len(qs), 10)

    def test_ids_unique(self):
        _, idx, _ = build()
        qs = QuestionGenerator(idx, GenConfig(n=10)).generate()
        self.assertEqual(len({q.question_id for q in qs}), 10)

    def test_has_rubric(self):
        _, idx, _ = build()
        for q in QuestionGenerator(idx, GenConfig(n=6)).generate():
            self.assertGreater(len(q.rubric.items), 0)
            for it in q.rubric.items:
                self.assertTrue(it.keywords)

    def test_multihop_present(self):
        _, idx, _ = build()
        qs = QuestionGenerator(idx, GenConfig(n=30)).generate()
        self.assertTrue(any(q.hops >= 2 for q in qs))

    def test_no_leak(self):
        _, idx, _ = build()
        qs = QuestionGenerator(idx, GenConfig(n=20)).generate()
        for q in qs:
            vals = numeric_keywords([k for it in q.rubric.items for k in it.keywords])
            self.assertFalse(any(v in q.question for v in vals), q.question)

    def test_verify_pass(self):
        _, idx, _ = build()
        qs = QuestionGenerator(idx, GenConfig(n=12)).generate()
        self.assertEqual(verify_batch(qs, idx)["pass_rate"], 1.0)

    def test_difficulty_range(self):
        _, idx, _ = build()
        for q in QuestionGenerator(idx, GenConfig(n=10)).generate():
            self.assertGreaterEqual(q.difficulty, 0.0)
            self.assertLessEqual(q.difficulty, 1.0)

    def test_bucket(self):
        self.assertEqual(bucket(0.1), "easy")
        self.assertEqual(bucket(0.45), "medium")
        self.assertEqual(bucket(0.9), "hard")

    def test_deterministic(self):
        _, idx, _ = build()
        a = [q.question for q in QuestionGenerator(idx, GenConfig(n=6, seed=3)).generate()]
        b = [q.question for q in QuestionGenerator(idx, GenConfig(n=6, seed=3)).generate()]
        self.assertEqual(a, b)

    def test_stats(self):
        _, idx, _ = build()
        g = QuestionGenerator(idx, GenConfig(n=8))
        g.generate()
        st = g.stats.to_dict()
        self.assertEqual(st["accepted"], 8)
        self.assertGreater(st["candidates"], 0)


if __name__ == "__main__":
    unittest.main()
