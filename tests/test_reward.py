import unittest

from envforge.questions.generator import GenConfig, QuestionGenerator
from envforge.questions.rubric import score_answer
from envforge.rl.reward import RewardConfig, compute_reward
from envforge.types import ResearchTrace, ToolCall
from tests.fixtures import build


def fake_trace(answer: str, calls: int = 2, finished: bool = True) -> ResearchTrace:
    t = ResearchTrace(question_id="q1", answer=answer, finished=finished)
    t.steps = [ToolCall(i, "search", {}, True) for i in range(calls)]
    return t


class TestReward(unittest.TestCase):
    def setUp(self):
        _, idx, _ = build()
        self.q = QuestionGenerator(idx, GenConfig(n=1)).generate()[0]

    def test_full_coverage_high(self):
        answer = "；".join(k for it in self.q.rubric.items for k in it.keywords)
        t = fake_trace(answer, 2)
        t.citations = list(self.q.gold_urls)
        bd = compute_reward(t, self.q)
        self.assertGreater(bd.coverage, 0.99)
        self.assertGreater(bd.total, 0.9)

    def test_empty_answer_low(self):
        bd = compute_reward(fake_trace("不知道", 2), self.q)
        self.assertEqual(bd.coverage, 0.0)
        self.assertLess(bd.total, 0.2)

    def test_unfinished_penalty(self):
        bd = compute_reward(fake_trace("x" * 20, 3, finished=False), self.q)
        self.assertIn("unfinished", bd.notes)

    def test_step_penalty_grows(self):
        a = compute_reward(fake_trace("x", 2), self.q)
        b = compute_reward(fake_trace("x", 100), self.q)
        self.assertGreater(b.penalty, a.penalty)

    def test_citation_score(self):
        t = fake_trace("x", 2)
        t.citations = self.q.gold_urls[:1]
        bd = compute_reward(t, self.q)
        self.assertGreater(bd.citation, 0.0)

    def test_total_non_negative(self):
        bd = compute_reward(fake_trace("x", 500, finished=False), self.q)
        self.assertGreaterEqual(bd.total, 0.0)

    def test_custom_config(self):
        cfg = RewardConfig(coverage_weight=2.0)
        answer = "；".join(k for it in self.q.rubric.items for k in it.keywords)
        bd = compute_reward(fake_trace(answer, 1), self.q, cfg)
        self.assertGreater(bd.total, 0.8)
        self.assertLessEqual(bd.total, 1.0)


if __name__ == "__main__":
    unittest.main()
