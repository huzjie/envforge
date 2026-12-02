import unittest

from envforge.corpus.loader import load_documents, load_markdown, parse_front_matter
from envforge.errors import CorpusError
from tests.fixtures import ROOT


class TestLoader(unittest.TestCase):
    def test_front_matter(self):
        meta, body = parse_front_matter("---\ntitle: T\npublished: 2026-01-01\n---\n正文")
        self.assertEqual(meta["title"], "T")
        self.assertEqual(body.strip(), "正文")

    def test_no_front_matter(self):
        meta, body = parse_front_matter("正文")
        self.assertEqual(meta, {})
        self.assertEqual(body, "正文")

    def test_unclosed_front_matter(self):
        meta, body = parse_front_matter("---\ntitle: T\n正文")
        self.assertEqual(meta, {})
        self.assertIn("title", body)

    def test_load_markdown_title_from_h1(self):
        p = ROOT / "data" / "corpus" / "01-xq900-spec.md"
        doc = load_markdown(p)
        self.assertIn("XQ-900", doc.title)
        self.assertEqual(doc.published, "2026-03-10")
        self.assertGreater(doc.authority, 0.8)

    def test_load_dir(self):
        docs = load_documents(ROOT / "data" / "corpus")
        self.assertEqual(len(docs), 12)
        self.assertEqual(docs[0].published <= docs[-1].published, True)

    def test_missing_dir_raises(self):
        with self.assertRaises(CorpusError):
            load_documents(ROOT / "data" / "nope")


if __name__ == "__main__":
    unittest.main()
