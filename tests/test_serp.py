import unittest

from envforge.web.clock import SimClock
from envforge.web.serp import build_serp, rerank_by_authority
from tests.fixtures import small_index


class TestSerp(unittest.TestCase):
    def test_basic(self):
        _, idx = small_index()
        res = build_serp(idx, "液冷 PUE", clock=SimClock("2026-12-01"), top_k=3)
        self.assertGreater(len(res), 0)
        self.assertEqual(res[0].position, 1)

    def test_positions_sequential(self):
        _, idx = small_index()
        res = build_serp(idx, "液冷", top_k=3, distractors=0)
        self.assertEqual([r.position for r in res], list(range(1, len(res) + 1)))

    def test_snippet_nonempty(self):
        _, idx = small_index()
        for r in build_serp(idx, "液冷 PUE", top_k=3):
            self.assertTrue(r.snippet)

    def test_as_of_filters(self):
        _, idx = small_index()
        res = build_serp(idx, "液冷 PUE", clock=SimClock("2026-01-15"), top_k=5)
        for r in res:
            self.assertLessEqual(r.published, "2026-01-15")

    def test_empty(self):
        _, idx = small_index()
        self.assertEqual(build_serp(idx, "zzz"), [])

    def test_rerank(self):
        _, idx = small_index()
        res = build_serp(idx, "液冷 PUE", top_k=3)
        rr = rerank_by_authority(res, idx)
        self.assertEqual(len(rr), len(res))
        self.assertEqual([r.position for r in rr], list(range(1, len(rr) + 1)))

    def test_deterministic(self):
        _, idx = small_index()
        a = [r.url for r in build_serp(idx, "液冷", seed=3, top_k=3)]
        b = [r.url for r in build_serp(idx, "液冷", seed=3, top_k=3)]
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
