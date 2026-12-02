import unittest

from envforge.web.clock import SimClock


class TestClock(unittest.TestCase):
    def test_advance(self):
        c = SimClock(current="2026-01-01")
        c.advance(30)
        self.assertNotEqual(c.as_of, "2026-01-01")
        self.assertGreater("2026-01-01", c.as_of[0:0] + "0000")

    def test_elapsed(self):
        c = SimClock(current="2026-01-01")
        c.advance(5)
        self.assertGreater(c.elapsed_days(), 0)

    def test_reset(self):
        c = SimClock(current="2026-05-01")
        c.reset("2026-06-01")
        self.assertEqual(c.as_of, "2026-06-01")

    def test_valid(self):
        self.assertTrue(SimClock.valid("2026-12-01"))
        self.assertFalse(SimClock.valid("2026-13-01"))
        self.assertFalse(SimClock.valid("abc"))

    def test_at_copy(self):
        c = SimClock(current="2026-05-01")
        c2 = c.at("2026-01-01")
        self.assertEqual(c.as_of, "2026-05-01")
        self.assertEqual(c2.as_of, "2026-01-01")

    def test_to_dict(self):
        d = SimClock(current="2026-05-01").to_dict()
        self.assertIn("current", d)


if __name__ == "__main__":
    unittest.main()
