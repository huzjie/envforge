import unittest

from envforge.index.inverted import BM25Index
from tests.fixtures import small_index


class TestBM25(unittest.TestCase):
    def setUp(self):
        self.chunks, self.index = small_index()

    def test_search_returns(self):
        hits = self.index.search("液冷 PUE")
        self.assertGreater(len(hits), 0)

    def test_scores_descending(self):
        hits = self.index.search("液冷 PUE")
        scores = [h.score for h in hits]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_as_of_filter(self):
        hits = self.index.search("液冷 PUE", as_of="2026-01-15")
        for h in hits:
            self.assertLessEqual(h.chunk.published, "2026-01-15")

    def test_as_of_excludes_all(self):
        self.assertEqual(self.index.search("液冷", as_of="2020-01-01"), [])

    def test_empty_query(self):
        self.assertEqual(self.index.search("   "), [])

    def test_unknown_term(self):
        self.assertEqual(self.index.search("zzzznotexist"), [])

    def test_stats(self):
        st = self.index.stats()
        self.assertEqual(st["chunks"], 3)
        self.assertGreater(st["vocab"], 5)
        self.assertGreater(st["avgdl"], 0)

    def test_idf_positive(self):
        self.assertGreater(self.index.idf("液冷", 3, 1), 0)

    def test_explain_sums_to_score(self):
        hits = self.index.search("液冷 PUE")
        top = hits[0]
        parts = self.index.explain("液冷 PUE", top.chunk_id)
        self.assertAlmostEqual(sum(parts.values()), top.score, places=4)

    def test_by_url(self):
        self.assertEqual(len(self.index.by_url("https://a/1")), 1)

    def test_docs_count(self):
        self.assertEqual(self.index.docs_count(), 3)
        self.assertEqual(self.index.docs_count("2026-01-01"), 1)

    def test_no_duplicate_add(self):
        before = self.index.size
        self.index.add(self.chunks[0])
        self.assertEqual(self.index.size, before)


if __name__ == "__main__":
    unittest.main()
