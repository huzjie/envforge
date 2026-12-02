import unittest

from envforge.pipeline import build_all, build_env, build_index, build_questions
from tests.fixtures import corpus_cfg


class TestPipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = corpus_cfg()

    def test_build_index(self):
        chunks, idx, stats = build_index(self.cfg)
        self.assertGreater(len(chunks), 0)
        self.assertEqual(idx.size, len(chunks))
        self.assertGreater(stats.n_docs, 0)

    def test_build_env(self):
        chunks, idx, _ = build_index(self.cfg)
        env = build_env(self.cfg, chunks, idx)
        self.assertIsNotNone(env.clock)

    def test_build_questions(self):
        _, idx, _ = build_index(self.cfg)
        qs, stats = build_questions(self.cfg, idx)
        self.assertGreater(len(qs), 0)
        self.assertIn("accepted", stats)

    def test_build_all(self):
        built = build_all(self.cfg)
        self.assertIsNotNone(built.index)
        self.assertIsNotNone(built.env)
        self.assertGreater(len(built.questions), 0)


if __name__ == "__main__":
    unittest.main()
