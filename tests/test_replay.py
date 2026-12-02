import unittest

from envforge.agents.loop import ResearchAgent
from envforge.agents.policy import HeuristicPolicy
from envforge.questions.generator import GenConfig, QuestionGenerator
from envforge.web.simulator import SearchEnvironment
from envforge.web.replay import replay
from tests.fixtures import build


class TestReplay(unittest.TestCase):
    def test_replay_no_mismatch(self):
        chunks, idx, _ = build()
        qs = QuestionGenerator(idx, GenConfig(n=3)).generate()
        env = SearchEnvironment(chunks, index=idx)
        tr = ResearchAgent(HeuristicPolicy(), env).run(qs[0])
        env.reset_ledger()
        r = replay(env, tr)
        self.assertEqual(r["mismatches"], 0)

    def test_replay_counts_steps(self):
        chunks, idx, _ = build()
        qs = QuestionGenerator(idx, GenConfig(n=1)).generate()
        env = SearchEnvironment(chunks, index=idx)
        tr = ResearchAgent(HeuristicPolicy(), env).run(qs[0])
        self.assertEqual(replay(env, tr)["steps"], len(tr.steps))


if __name__ == "__main__":
    unittest.main()
