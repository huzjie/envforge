import tempfile
import unittest
from pathlib import Path

from envforge.observability.journal import Journal
from envforge.observability.metrics import MetricsRegistry


class TestMetrics(unittest.TestCase):
    def test_counter(self):
        m = MetricsRegistry()
        m.incr("calls")
        m.incr("calls", 2)
        self.assertEqual(m.counters["calls"], 3)

    def test_gauge(self):
        m = MetricsRegistry()
        m.set("pue", 1.18)
        self.assertAlmostEqual(m.gauges["pue"], 1.18)

    def test_histogram(self):
        m = MetricsRegistry()
        for v in (1, 2, 3, 4):
            m.observe("lat", v)
        s = m.summary()["histograms"]["lat"]
        self.assertEqual(s["count"], 4)
        self.assertAlmostEqual(s["mean"], 2.5)

    def test_reset(self):
        m = MetricsRegistry()
        m.incr("x")
        m.reset()
        self.assertEqual(m.counters, {})


class TestJournal(unittest.TestCase):
    def test_log_memory(self):
        j = Journal()
        j.log("step", n=1)
        self.assertEqual(j.kinds()["step"], 1)

    def test_log_file(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "j.jsonl"
            j = Journal(p)
            j.log("a")
            j.log("b")
            j2 = Journal(p)
            self.assertEqual(len(j2.load()), 2)


if __name__ == "__main__":
    unittest.main()
