import unittest

from envforge.questions.verifier import (check_leakage, check_reachable,
                                         numeric_keywords, verify_batch)
from envforge.questions.generator import GenConfig, QuestionGenerator
from tests.fixtures import build, small_index


class TestVerifier(unittest.TestCase):
    def test_leakage_true(self):
        self.assertTrue(check_leakage("功耗是 700W 吗", ["700W"]))

    def test_leakage_false(self):
        self.assertFalse(check_leakage("功耗是多少", ["700W"]))

    def test_reachable(self):
        _, idx = small_index()
        r = check_reachable("液冷 PUE", ["d1", "d3"], idx)
        self.assertTrue(r["reachable"])

    def test_unreachable(self):
        _, idx = small_index()
        r = check_reachable("光模块交期", ["d1"], idx)
        self.assertFalse(r["reachable"])

    def test_numeric_keywords(self):
        kws = numeric_keywords(["700W", "XQ-900", "1.18", "液冷"])
        self.assertEqual(kws, ["700W", "1.18"])

    def test_verify_batch(self):
        _, idx, _ = build()
        qs = QuestionGenerator(idx, GenConfig(n=8)).generate()
        r = verify_batch(qs, idx)
        self.assertEqual(r["n"], 8)
        self.assertGreaterEqual(r["pass_rate"], 0.9)


if __name__ == "__main__":
    unittest.main()
