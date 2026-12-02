import unittest

from envforge.utils.hashing import fnv1a, hamming64, hex64, simhash64


class TestHashing(unittest.TestCase):
    def test_fnv_deterministic(self):
        self.assertEqual(fnv1a("abc"), fnv1a("abc"))

    def test_fnv_differs(self):
        self.assertNotEqual(fnv1a("abc"), fnv1a("abd"))

    def test_hex_len(self):
        self.assertEqual(len(hex64("abc", 12)), 12)

    def test_simhash_identical(self):
        toks = ["液冷", "pue", "1.18"]
        self.assertEqual(hamming64(simhash64(toks), simhash64(toks)), 0)

    def test_simhash_near(self):
        a = simhash64(["液冷", "pue", "1.18", "数据中心"])
        b = simhash64(["液冷", "pue", "1.18", "机房"])
        self.assertLessEqual(hamming64(a, b), 20)

    def test_simhash_far(self):
        a = simhash64(["液冷", "pue", "1.18"])
        b = simhash64(["光模块", "800g", "交期"])
        self.assertGreater(hamming64(a, b), 5)

    def test_empty(self):
        self.assertEqual(simhash64([]), 0)


if __name__ == "__main__":
    unittest.main()
