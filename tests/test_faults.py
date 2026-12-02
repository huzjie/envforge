import unittest

from envforge.web.faults import FaultConfig, FaultInjector


class TestFaults(unittest.TestCase):
    def test_zero_rate_no_fault(self):
        f = FaultInjector(FaultConfig(seed=1))
        for i in range(50):
            self.assertIsNone(f.check("search", f"q{i}"))

    def test_full_rate_always_fault(self):
        f = FaultInjector(FaultConfig(p_timeout=1.0, seed=1))
        self.assertIsNotNone(f.check("search", "q"))

    def test_deterministic(self):
        a = FaultInjector(FaultConfig(p_timeout=0.5, seed=3))
        ra = [a.check("search", f"q{i}") for i in range(20)]
        b = FaultInjector(FaultConfig(p_timeout=0.5, seed=3))
        rb = [b.check("search", f"q{i}") for i in range(20)]
        self.assertEqual(ra, rb)

    def test_counts(self):
        f = FaultInjector(FaultConfig(p_timeout=0.5, seed=5))
        for i in range(30):
            f.check("search", f"q{i}")
        st = f.stats()
        self.assertEqual(sum(st["counts"].values()), 30)
        self.assertGreater(st["failure_rate"], 0.0)

    def test_latency_jitter(self):
        f = FaultInjector(FaultConfig(latency_jitter_s=0.2, seed=2))
        vals = [f.latency(1.0) for _ in range(5)]
        self.assertTrue(all(0.8 <= v <= 1.2 for v in vals))

    def test_reset(self):
        f = FaultInjector(FaultConfig(p_timeout=1.0))
        f.check("search", "q")
        f.reset()
        self.assertEqual(sum(f.counts.values()), 0)


if __name__ == "__main__":
    unittest.main()
