import unittest

from envforge.agents.loop import ResearchAgent
from envforge.agents.policy import HeuristicPolicy, MockCompetencePolicy
from envforge.questions.generator import GenConfig, QuestionGenerator
from envforge.questions.rubric import score_answer
from envforge.web.simulator import SearchEnvironment
from tests.fixtures import build


class TestPolicy(unittest.TestCase):
    def setUp(self):
        self.chunks, self.idx, _ = build()
        self.qs = QuestionGenerator(self.idx, GenConfig(n=5)).generate()
        self.env = SearchEnvironment(self.chunks, index=self.idx)

    def test_heuristic_finishes(self):
        tr = ResearchAgent(HeuristicPolicy(), self.env).run(self.qs[0])
        self.assertTrue(tr.finished)
        self.assertTrue(tr.answer)

    def test_heuristic_high_coverage(self):
        covs = []
        for q in self.qs:
            self.env.reset_ledger()
            tr = ResearchAgent(HeuristicPolicy(), self.env).run(q)
            covs.append(score_answer(tr.answer, q.rubric).coverage)
        self.assertGreater(sum(covs) / len(covs), 0.7)

    def test_mock_monotone(self):
        def cov(skill):
            pol = MockCompetencePolicy(skill=skill, seed=5)
            vals = []
            for q in self.qs:
                self.env.reset_ledger()
                tr = ResearchAgent(pol, self.env).run(q)
                vals.append(score_answer(tr.answer, q.rubric).coverage)
            return sum(vals) / len(vals)

        hi, lo = cov(0.95), cov(0.1)
        self.assertGreater(hi, lo)

    def test_mock_reset(self):
        pol = MockCompetencePolicy(0.5)
        pol.reset("问题一？")
        self.assertEqual(pol.question, "问题一？")

    def test_single_shot_strategy(self):
        tr = ResearchAgent(HeuristicPolicy(strategy="single_shot"), self.env).run(self.qs[0])
        self.assertTrue(tr.finished)


if __name__ == "__main__":
    unittest.main()
