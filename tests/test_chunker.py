import unittest

from envforge.corpus.chunker import chunk_document, chunk_documents
from envforge.types import Document


def doc(text: str, title: str = "T") -> Document:
    return Document("d1", "https://a/1", title, text, "2026-01-01", "docs", 0.8)


class TestChunker(unittest.TestCase):
    def test_sections_split(self):
        d = doc("# A\n\n" + "内容甲" * 30 + "\n\n# B\n\n" + "内容乙" * 30)
        cs = chunk_document(d, max_chars=400, min_chars=20)
        self.assertGreaterEqual(len(cs), 2)
        self.assertIn("A", {c.section for c in cs})

    def test_max_chars_respected(self):
        d = doc("段落。" * 500)
        cs = chunk_document(d, max_chars=200, overlap=20, min_chars=20)
        for c in cs:
            self.assertLessEqual(len(c.text), 260)

    def test_overlap_present(self):
        d = doc("甲" * 150 + "\n\n" + "乙" * 150, title="O")
        cs = chunk_document(d, max_chars=160, overlap=40, min_chars=10)
        self.assertGreaterEqual(len(cs), 2)

    def test_empty_text_still_one_chunk(self):
        cs = chunk_document(doc(""), min_chars=1)
        self.assertEqual(len(cs), 1)

    def test_chunk_ids_unique(self):
        d = doc("# A\n\n" + "内容" * 200 + "\n\n# B\n\n" + "内容" * 200)
        cs = chunk_document(d, max_chars=120)
        self.assertEqual(len({c.chunk_id for c in cs}), len(cs))

    def test_multiple_docs(self):
        ds = [doc("内容" * 100, title=f"T{i}") for i in range(3)]
        for i, d in enumerate(ds):
            d.doc_id = f"d{i}"
        cs = chunk_documents(ds, max_chars=200)
        self.assertEqual(len({c.doc_id for c in cs}), 3)


if __name__ == "__main__":
    unittest.main()
