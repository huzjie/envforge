import unittest

from envforge.rl.buffer import ExperienceBuffer


class TestBuffer(unittest.TestCase):
    def test_add_and_size(self):
        b = ExperienceBuffer(8)
        b.add({"question_id": "q1", "mean_reward": 0.5, "difficulty": 0.1})
        self.assertEqual(b.stats()["size"], 1)

    def test_dedupe_by_question(self):
        b = ExperienceBuffer(8)
        b.add({"question_id": "q1", "mean_reward": 0.1})
        b.add({"question_id": "q1", "mean_reward": 0.9})
        self.assertEqual(b.stats()["size"], 1)
        self.assertAlmostEqual(b.stats()["mean_reward"], 0.9)

    def test_capacity(self):
        b = ExperienceBuffer(3)
        for i in range(10):
            b.add({"question_id": f"q{i}", "mean_reward": 0.5})
        self.assertEqual(b.stats()["size"], 3)

    def test_sample_by_difficulty(self):
        b = ExperienceBuffer(10)
        b.add({"question_id": "a", "difficulty": 0.1})
        b.add({"question_id": "b", "difficulty": 0.9})
        out = b.sample(1, difficulty=0.88, tol=0.1)
        self.assertEqual(out[0]["question_id"], "b")

    def test_clear(self):
        b = ExperienceBuffer(4)
        b.add({"question_id": "q"})
        b.clear()
        self.assertEqual(b.stats()["size"], 0)

    def test_extend(self):
        b = ExperienceBuffer(10)
        n = b.extend([{"question_id": "a"}, {"question_id": "b"}])
        self.assertEqual(n, 2)


if __name__ == "__main__":
    unittest.main()
