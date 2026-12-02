import unittest

from envforge.bench import run_bench
from tests.fixtures import corpus_cfg


class TestBench(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.res = run_bench(corpus_cfg())

    def test_keys(self):
        for k in ("retrieval", "cost_rollout", "cost_training", "reward_curve", "sim2real"):
            self.assertIn(k, self.res)

    def test_reward_monotone(self):
        self.assertTrue(self.res["reward_monotone"])

    def test_curve_rises(self):
        c = self.res["reward_curve"]
        self.assertGreater(c[-1]["coverage"], c[0]["coverage"])

    def test_cost_saving(self):
        self.assertGreater(self.res["cost_training"]["saving_ratio"], 0.9)

    def test_retrieval_good(self):
        self.assertGreaterEqual(self.res["retrieval"]["recall@5"], 0.8)

    def test_sim2real_gap_bounded(self):
        self.assertLess(self.res["sim2real"]["relative_drop"], 0.5)


if __name__ == "__main__":
    unittest.main()
