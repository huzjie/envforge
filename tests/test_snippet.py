import unittest

from envforge.index.snippet import highlight, make_snippet, snippet_coverage


class TestSnippet(unittest.TestCase):
    def test_short_text_unchanged(self):
        self.assertEqual(make_snippet("短文本", "短"), "短文本")

    def test_width_respected(self):
        text = "句子。" * 200
        self.assertLessEqual(len(make_snippet(text, "句子", width=100)), 105)

    def test_picks_query_sentence(self):
        text = "无关内容一段。" * 10 + "液冷把 PUE 降到 1.18，这是关键结论。" + "又无关。" * 10
        s = make_snippet(text, "PUE 1.18", width=60)
        self.assertIn("1.18", s)

    def test_empty(self):
        self.assertEqual(make_snippet("", "x"), "")

    def test_highlight(self):
        self.assertIn("[液冷]", highlight("液冷方案", "液冷"))

    def test_coverage(self):
        self.assertAlmostEqual(snippet_coverage("液冷 PUE", "液冷 PUE"), 1.0)


if __name__ == "__main__":
    unittest.main()
