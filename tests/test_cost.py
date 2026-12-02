import unittest

from envforge.observability.cost import CostModel, SearchCostReport


class TestCost(unittest.TestCase):
    def test_compare(self):
        cm = CostModel()
        r = cm.compare(120)
        self.assertGreater(r["speedup"], 1)

    def test_compare_large_scale(self):
        # 建环境有一次性成本，只有在足够多查询量后才回本
        r = CostModel().compare(10_000_000)
        self.assertGreater(r["live_usd"], r["sim_usd"])

    def test_rollout_excludes_build(self):
        cm = CostModel()
        r = cm.per_rollout(120)
        self.assertLess(r["sim_usd"], 1.0)

    def test_training_run(self):
        r = CostModel().training_run(1000, 120)
        self.assertEqual(r["n_queries"], 120000)
        self.assertGreater(r["saving_ratio"], 0.5)

    def test_break_even(self):
        r = CostModel().compare(100)
        self.assertIsNotNone(r["break_even_queries"])

    def test_report(self):
        rep = SearchCostReport(ledger_cost_usd=0.001, searches=100)
        d = rep.to_dict()
        self.assertAlmostEqual(d["equivalent_live_usd"], 0.05)
        self.assertGreater(d["saving_ratio"], 0.9)


if __name__ == "__main__":
    unittest.main()
