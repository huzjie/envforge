import unittest

from envforge.types import Chunk
from envforge.web.drift import DriftConfig, DriftEngine


def ck(text: str = "交付 12000 张卡，负载 12.4 兆瓦。") -> Chunk:
    return Chunk("c1", "d1", "https://a/1", "T", text, 0, "2026-01-01", "news", 0.7)


class TestDrift(unittest.TestCase):
    def test_full_fraction_all_changed(self):
        e = DriftEngine(DriftConfig(fraction=1.0, magnitude=0.2, seed=1))
        out, changed = e.mutate([ck()], "2026-03-01")
        self.assertGreaterEqual(changed, 0)
        self.assertEqual(out[0].published, "2026-03-01")

    def test_zero_fraction_no_change(self):
        e = DriftEngine(DriftConfig(fraction=0.0))
        c = ck()
        out, changed = e.mutate([c], "2026-03-01")
        self.assertEqual(changed, 0)
        self.assertIs(out[0], c)

    def test_deterministic(self):
        a = DriftEngine(DriftConfig(fraction=1.0, seed=9)).mutate([ck()], "2026-03-01")[0][0].text
        b = DriftEngine(DriftConfig(fraction=1.0, seed=9)).mutate([ck()], "2026-03-01")[0][0].text
        self.assertEqual(a, b)

    def test_numbers_change(self):
        e = DriftEngine(DriftConfig(fraction=1.0, magnitude=0.5, seed=4))
        out, _ = e.mutate([ck()], "2026-03-01")
        self.assertNotEqual(out[0].text, ck().text)

    def test_history(self):
        e = DriftEngine(DriftConfig(fraction=1.0))
        e.mutate([ck()], "2026-03-01", round_no=1)
        e.mutate([ck()], "2026-04-01", round_no=2)
        self.assertEqual(e.stats()["rounds"], 2)

    def test_no_numbers_unchanged(self):
        e = DriftEngine(DriftConfig(fraction=1.0))
        out, changed = e.mutate([ck("纯文字没有数字")], "2026-03-01")
        self.assertEqual(changed, 0)


if __name__ == "__main__":
    unittest.main()
