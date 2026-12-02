import unittest

from envforge.agents.policy import HeuristicPolicy, MockCompetencePolicy
from envforge.eval.report import render_markdown
from envforge.eval.suite import EvalConfig, retrieval_eval, run_suite
from envforge.pipeline import build_all
from tests.fixtures import corpus_cfg


class TestSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = build_all(corpus_cfg())

    def test_run_suite(self):
        res = run_suite(self.built.env, self.built.questions[:3], lambda i: HeuristicPolicy(),
                        EvalConfig(group_size=1, max_steps=10))
        self.assertEqual(len(res.rows), 3)
        self.assertIn("coverage_mean", res.summary)

    def test_retrieval(self):
        r = retrieval_eval(self.built.questions, self.built.index)
        self.assertIn("recall@5", r)
        self.assertGreaterEqual(r["mrr"], 0.0)

    def test_report(self):
        res = run_suite(self.built.env, self.built.questions[:2], lambda i: HeuristicPolicy(),
                        EvalConfig(group_size=1, max_steps=8))
        md = render_markdown(res.to_dict())
        self.assertIn("# envforge", md)
        self.assertIn("检索质量", md)

    def test_summary_keys(self):
        res = run_suite(self.built.env, self.built.questions[:2], lambda i: MockCompetencePolicy(0.5),
                        EvalConfig(group_size=2, max_steps=8))
        for k in ("pass_at_k", "coverage_mean", "tool_calls_mean", "cost_usd_per_task"):
            self.assertIn(k, res.summary)


if __name__ == "__main__":
    unittest.main()
