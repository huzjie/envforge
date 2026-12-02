import unittest

from envforge.questions.rubric import build_rubric, rubric_from_sentences, score_answer


class TestRubric(unittest.TestCase):
    def setUp(self):
        self.rubric = build_rubric([
            {"claim": "功耗 700W", "keywords": ["700W"]},
            {"claim": "带宽 4.8TB/s", "keywords": ["4.8TB/s"]},
        ])

    def test_full_hit(self):
        sc = score_answer("单卡功耗 700W，带宽 4.8TB/s", self.rubric)
        self.assertEqual(sc.coverage, 1.0)
        self.assertTrue(sc.passed)

    def test_partial(self):
        sc = score_answer("功耗 700W", self.rubric)
        self.assertEqual(sc.coverage, 0.5)

    def test_missing_required(self):
        sc = score_answer("带宽 4.8TB/s", self.rubric)
        self.assertEqual(sc.coverage, 0.5)
        self.assertIn("r1", sc.missing_required)

    def test_empty_answer(self):
        self.assertEqual(score_answer("", self.rubric).coverage, 0.0)

    def test_normalization_spaces(self):
        sc = score_answer("功耗 700 W，带宽 4.8 TB/s", self.rubric)
        self.assertEqual(sc.coverage, 1.0)

    def test_partial_when_only_one(self):
        self.assertEqual(score_answer("带宽为 4.8 TB/s", self.rubric).coverage, 0.5)

    def test_empty_rubric(self):
        self.assertEqual(score_answer("任意", build_rubric([])).coverage, 0.0)

    def test_rubric_from_sentences(self):
        r = rubric_from_sentences([("s1", ["1"]), ("s2", [])])
        self.assertEqual(len(r.items), 1)

    def test_weights(self):
        r = build_rubric([{"claim": "a", "keywords": ["a"], "weight": 3.0},
                          {"claim": "b", "keywords": ["b"], "weight": 1.0}])
        self.assertEqual(score_answer("a", r).coverage, 0.75)


if __name__ == "__main__":
    unittest.main()
