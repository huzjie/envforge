import unittest

from envforge.web.clock import SimClock
from envforge.web.faults import FaultConfig, FaultInjector
from envforge.web.simulator import EnvConfig, SearchEnvironment
from tests.fixtures import small_index


class TestSimulator(unittest.TestCase):
    def _env(self, **kw) -> SearchEnvironment:
        chunks, idx = small_index()
        return SearchEnvironment(chunks, index=idx, clock=SimClock("2026-12-01"),
                                 cfg=EnvConfig(**kw))

    def test_search_ok(self):
        r = self._env().search("液冷 PUE")
        self.assertTrue(r["ok"])
        self.assertGreater(len(r["results"]), 0)

    def test_ledger_counts(self):
        env = self._env()
        env.search("液冷")
        env.search("风冷")
        self.assertEqual(env.ledger.searches, 2)
        self.assertGreater(env.ledger.cost_usd, 0)

    def test_cache_hit(self):
        env = self._env()
        env.search("液冷")
        r = env.search("液冷")
        self.assertTrue(r.get("cached"))
        self.assertEqual(env.ledger.cache_hits, 1)

    def test_fetch_ok(self):
        env = self._env()
        r = env.search("液冷")
        url = r["results"][0]["url"]
        body = env.fetch(url)
        self.assertTrue(body["ok"])
        self.assertGreater(len(body["content"]), 0)

    def test_fetch_404(self):
        env = self._env()
        body = env.fetch("https://nope/x")
        self.assertEqual(body["status"], 404)

    def test_rate_limit(self):
        chunks, idx = small_index()
        env = SearchEnvironment(chunks, index=idx,
                                faults=FaultInjector(FaultConfig(p_rate_limit=1.0, seed=1)),
                                cfg=EnvConfig())
        r = env.search("液冷")
        self.assertFalse(r["ok"])
        self.assertIn("429", r["error"])

    def test_advance_clears_cache(self):
        env = self._env()
        env.search("液冷")
        env.advance(30)
        r = env.search("液冷")
        self.assertFalse(r.get("cached"))

    def test_stats(self):
        env = self._env()
        env.search("液冷")
        st = env.stats()
        self.assertIn("index", st)
        self.assertIn("ledger", st)

    def test_reset_ledger(self):
        env = self._env()
        env.search("液冷")
        env.reset_ledger()
        self.assertEqual(env.ledger.searches, 0)

    def test_max_calls(self):
        env = self._env(max_calls=1)
        env.search("液冷")
        r = env.search("风冷")
        self.assertFalse(r["ok"])


if __name__ == "__main__":
    unittest.main()
