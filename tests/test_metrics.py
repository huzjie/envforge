import unittest

from envforge.eval.metrics import (ci95, mean, mrr, pass_at_k, percentile,
                                   recall_at_k, stdev)


class TestMetrics(unittest.TestCase):
    def test_mean(self):
        self.assertAlmostEqual(mean([1, 2, 3]), 2.0)

    def test_mean_empty(self):
        self.assertEqual(mean([]), 0.0)

    def test_stdev(self):
        self.assertAlmostEqual(stdev([1, 1, 1]), 0.0)

    def test_stdev_single(self):
        self.assertEqual(stdev([5]), 0.0)

    def test_pass_at_k_edges(self):
        self.assertEqual(pass_at_k(4, 0, 1), 0.0)
        self.assertEqual(pass_at_k(4, 4, 1), 1.0)

    def test_pass_at_k_known(self):
        self.assertAlmostEqual(pass_at_k(4, 1, 1), 0.25)
        self.assertAlmostEqual(pass_at_k(4, 2, 1), 0.5)

    def test_pass_at_k_k_gt_n(self):
        self.assertEqual(pass_at_k(2, 1, 5), 1.0)

    def test_recall(self):
        self.assertAlmostEqual(recall_at_k(["a", "b"], ["b"], 2), 1.0)
        self.assertAlmostEqual(recall_at_k(["x"], ["b"], 1), 0.0)

    def test_mrr(self):
        self.assertAlmostEqual(mrr(["x", "y"], ["y"]), 0.5)
        self.assertEqual(mrr(["x"], ["y"]), 0.0)

    def test_percentile(self):
        self.assertEqual(percentile([1, 2, 3, 4, 5], 50), 3)

    def test_ci(self):
        lo, hi = ci95([1, 2, 3, 4, 5])
        self.assertLess(lo, hi)

    def test_ci_small_sample(self):
        self.assertEqual(ci95([1, 2]), (0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
