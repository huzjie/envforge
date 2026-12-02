import unittest

from envforge.agents.policy import MockCompetencePolicy
from envforge.eval.sim2real import compare_envs, make_perturbed_env
from envforge.eval.suite import EvalConfig
from envforge.pipeline import build_all
from tests.fixtures import corpus_cfg


class TestSim2Real(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = build_all(corpus_cfg())
        cls.dirty = make_perturbed_env(cls.built.chunks, cls.built.index)

    def test_perturbed_has_faults(self):
        self.assertGreater(self.dirty.cfg.distractors, self.built.env.cfg.distractors)

    def test_perturbed_clock_advanced(self):
        self.assertGreater(self.dirty.clock.as_of, self.built.env.clock.as_of)

    def test_compare(self):
        r = compare_envs(self.built.env, self.dirty, self.built.questions[:2],
                         lambda i: MockCompetencePolicy(0.9, seed=i),
                         EvalConfig(group_size=1, max_steps=10))
        self.assertIn("gap_coverage", r)
        self.assertGreaterEqual(r["gap_coverage"], -0.2)


if __name__ == "__main__":
    unittest.main()
