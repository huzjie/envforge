import unittest

from envforge.rl.advantage import explained_variance, grpo_advantage, group_advantage, normalize


class TestAdvantage(unittest.TestCase):
    def test_normalize_zero_mean(self):
        a = normalize([1.0, 2.0, 3.0])
        self.assertAlmostEqual(sum(a), 0.0, places=6)

    def test_normalize_unit_std(self):
        a = normalize([1.0, 2.0, 3.0])
        var = sum(x * x for x in a) / len(a)
        self.assertAlmostEqual(var, 1.0, places=5)

    def test_constant_zero(self):
        self.assertEqual(normalize([2.0, 2.0, 2.0]), [0.0, 0.0, 0.0])

    def test_clip(self):
        a = grpo_advantage([0.0, 0.0, 0.0, 10.0], clip=1.0)
        self.assertLessEqual(max(a), 1.0)

    def test_group(self):
        g = group_advantage([[1.0, 2.0], [5.0, 6.0]])
        self.assertEqual(len(g), 2)

    def test_explained_variance(self):
        ev = explained_variance([0.1, 0.2, 0.3], [0.5, 0.6, 0.7])
        self.assertGreater(ev, 0.5)

    def test_empty(self):
        self.assertEqual(grpo_advantage([]), [])


if __name__ == "__main__":
    unittest.main()
