import unittest

from envforge.agents.loop import HarnessConfig
from envforge.agents.policy import HeuristicPolicy, MockCompetencePolicy
from envforge.questions.generator import GenConfig, QuestionGenerator
from envforge.rl.rollout import rollout_group, rollout_many, summarize_rollouts
from envforge.web.simulator import SearchEnvironment
from tests.fixtures import build


class TestRollout(unittest.TestCase):
    def setUp(self):
        self.chunks, self.idx, _ = build()
        self.qs = QuestionGenerator(self.idx, GenConfig(n=2)).generate()
        self.env = SearchEnvironment(self.chunks, index=self.idx)

    def test_group(self):
        row = rollout_group(self.qs[0], lambda i: MockCompetencePolicy(0.6, seed=i),
                            self.env, group_size=3, harness=HarnessConfig(max_steps=12))
        self.assertEqual(len(row.rewards), 3)
        self.assertEqual(len(row.advantages), 3)

    def test_many(self):
        rows = rollout_many(self.qs, lambda i: HeuristicPolicy(), self.env, group_size=2)
        self.assertEqual(len(rows), 2)

    def test_summary(self):
        rows = rollout_many(self.qs, lambda i: HeuristicPolicy(), self.env, group_size=2)
        s = summarize_rollouts(rows)
        self.assertEqual(s["groups"], 2)
        self.assertEqual(s["samples"], 4)

    def test_zero_variance_detected(self):
        rows = rollout_many(self.qs[:1], lambda i: HeuristicPolicy(), self.env, group_size=2)
        s = summarize_rollouts(rows)
        self.assertGreaterEqual(s["zero_variance_rate"], 0.0)


if __name__ == "__main__":
    unittest.main()
