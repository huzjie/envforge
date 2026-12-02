import unittest

from envforge.types import (Chunk, Document, ResearchQuestion, ResearchTrace,
                            Rubric, RubricItem, ToolCall)


class TestTypes(unittest.TestCase):
    def test_document_roundtrip(self):
        d = Document("d1", "u", "t", "text")
        self.assertEqual(Document.from_dict(d.to_dict()).doc_id, "d1")

    def test_chunk_roundtrip(self):
        c = Chunk("c1", "d1", "u", "t", "x")
        self.assertEqual(Chunk.from_dict(c.to_dict()).chunk_id, "c1")

    def test_rubric_weight(self):
        r = Rubric([RubricItem("r1", "c", ["k"], 2.0), RubricItem("r2", "c", ["k"])])
        self.assertAlmostEqual(r.total_weight, 3.0)

    def test_question_roundtrip(self):
        q = ResearchQuestion("q1", "问题", Rubric([RubricItem("r1", "c", ["1"])]), ["d1"], ["u"])
        again = ResearchQuestion.from_dict(q.to_dict())
        self.assertEqual(again.question_id, "q1")
        self.assertEqual(len(again.rubric.items), 1)

    def test_trace_tool_calls(self):
        t = ResearchTrace("q1")
        t.steps = [ToolCall(1, "search", {"query": "x"}, True),
                   ToolCall(2, "fetch", {"url": "u"}, True)]
        self.assertEqual(t.tool_calls, 2)
        self.assertEqual(t.searched_queries, ["x"])
        self.assertEqual(t.fetched_urls, ["u"])


if __name__ == "__main__":
    unittest.main()
