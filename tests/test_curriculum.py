import unittest

from envforge.rl.curriculum import Curriculum, Stage
from envforge.types import ResearchQuestion


def q(qid: str, diff: float) -> ResearchQuestion:
    return ResearchQuestion(question_id=qid, question="q", rubric=None, difficulty=diff)


class TestCurriculum(unittest.TestCase):
    def test_stage_of(self):
        c = Curriculum()
        self.assertEqual(c.stage_of(q("a", 0.1)).name, "easy")
        self.assertEqual(c.stage_of(q("b", 0.45)).name, "medium")
        self.assertEqual(c.stage_of(q("c", 0.9)).name, "hard")

    def test_only_easy_unlocked(self):
        c = Curriculum()
        qs = [q("a", 0.1), q("b", 0.5), q("c", 0.9)]
        self.assertEqual([x.question_id for x in c.available(qs)], ["a"])

    def test_advance(self):
        c = Curriculum([Stage("easy", 0.0, 0.3, 0.5, True), Stage("medium", 0.3, 1.1, 0.3, False)])
        for i in range(4):
            c.record(q(f"x{i}", 0.1), 0.9)
        self.assertIn("unlocked", c.maybe_advance())

    def test_no_advance_below_target(self):
        c = Curriculum([Stage("easy", 0.0, 0.3, 0.9, True), Stage("medium", 0.3, 1.1, 0.3, False)])
        for i in range(4):
            c.record(q(f"x{i}", 0.1), 0.1)
        self.assertEqual(c.maybe_advance(), "")

    def test_next_batch(self):
        c = Curriculum()
        qs = [q(f"e{i}", 0.1) for i in range(10)]
        self.assertEqual(len(c.next_batch(qs, 4)), 4)

    def test_to_dict(self):
        self.assertIn("stages", Curriculum().to_dict())


if __name__ == "__main__":
    unittest.main()
