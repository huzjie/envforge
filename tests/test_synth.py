import unittest

from envforge.corpus.synth import distractor_chunks, expand_chunks
from tests.fixtures import build


class TestSynth(unittest.TestCase):
    def test_expand_count(self):
        chunks, _, _ = build()
        out = expand_chunks(chunks[:5], factor=3)
        self.assertEqual(len(out), 15)

    def test_expand_unique_ids(self):
        chunks, _, _ = build()
        out = expand_chunks(chunks[:5], factor=4)
        self.assertEqual(len({c.chunk_id for c in out}), 20)

    def test_expand_changes_text(self):
        chunks, _, _ = build()
        out = expand_chunks(chunks[:1], factor=2)
        self.assertNotEqual(out[0].text, out[1].text)

    def test_distractors(self):
        chunks, _, _ = build()
        d = distractor_chunks(chunks, n=10)
        self.assertEqual(len(d), 10)
        self.assertTrue(all(c.authority < 0.3 for c in d))

    def test_distractor_ids_unique(self):
        chunks, _, _ = build()
        d = distractor_chunks(chunks, n=10)
        self.assertEqual(len({c.chunk_id for c in d}), 10)


if __name__ == "__main__":
    unittest.main()
