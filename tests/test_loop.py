import unittest

from envforge.agents.loop import HarnessConfig, ResearchAgent
from envforge.agents.policy import HeuristicPolicy
from envforge.agents.trace import aggregate_traces, failure_attribution, summarize_trace
from envforge.questions.generator import GenConfig, QuestionGenerator
from envforge.web.simulator import SearchEnvironment
from tests.fixtures import build


class TestLoop(unittest.TestCase):
    def setUp(self):
        self.chunks, self.idx, _ = build()
        self.qs = QuestionGenerator(self.idx, GenConfig(n=3)).generate()
        self.env = SearchEnvironment(self.chunks, index=self.idx)

    def test_trace_fields(self):
        tr = ResearchAgent(HeuristicPolicy(), self.env).run(self.qs[0])
        self.assertEqual(tr.question_id, self.qs[0].question_id)
        self.assertGreater(tr.tool_calls, 0)
        self.assertGreater(tr.tokens, 0)

    def test_max_steps_stops(self):
        cfg = HarnessConfig(max_steps=1)
        tr = ResearchAgent(HeuristicPolicy(), self.env, cfg).run(self.qs[0])
        self.assertFalse(tr.finished)
        self.assertIn(tr.reason, {"max_steps", "budget_exhausted"})

    def test_budget_stops(self):
        cfg = HarnessConfig(max_tool_calls=1, max_steps=10)
        tr = ResearchAgent(HeuristicPolicy(), self.env, cfg).run(self.qs[0])
        self.assertFalse(tr.finished)

    def test_summarize(self):
        tr = ResearchAgent(HeuristicPolicy(), self.env).run(self.qs[0])
        s = summarize_trace(tr)
        self.assertIn("searches", s)
        self.assertIn("fetches", s)

    def test_aggregate(self):
        trs = [ResearchAgent(HeuristicPolicy(), self.env).run(q) for q in self.qs]
        agg = aggregate_traces(trs)
        self.assertEqual(agg["n"], 3)
        self.assertGreater(agg["finish_rate"], 0.0)

    def test_failure_attribution(self):
        cfg = HarnessConfig(max_steps=1)
        tr = ResearchAgent(HeuristicPolicy(), self.env, cfg).run(self.qs[0])
        attrs = failure_attribution([tr])
        self.assertEqual(sum(attrs.values()), 1)

    def test_serializable(self):
        tr = ResearchAgent(HeuristicPolicy(), self.env).run(self.qs[0])
        d = tr.to_dict()
        self.assertIn("steps", d)


if __name__ == "__main__":
    unittest.main()
