import unittest

from envforge.corpus.cleaner import clean_text, strip_repeated_lines


class TestCleaner(unittest.TestCase):
    def test_remove_boilerplate(self):
        t = "正文一段。\n版权所有 2026\n正文二段。"
        self.assertNotIn("版权所有", clean_text(t))

    def test_idempotent(self):
        t = "第一段。\n\n\n\n第二段。\n返回顶部"
        once = clean_text(t)
        self.assertEqual(clean_text(once), once)

    def test_zero_width_removed(self):
        self.assertNotIn("\u200b", clean_text("a\u200bb"))

    def test_keep_boilerplate_flag(self):
        t = "版权声明\n正文"
        self.assertIn("版权声明", clean_text(t, drop_boilerplate=False))

    def test_strip_repeated(self):
        shared = "本报告由某某研究院编制，数据截至上季度末，仅供参考使用"
        texts = [f"{shared}\n正文{i}" for i in range(3)]
        out = strip_repeated_lines(texts)
        for t in out:
            self.assertNotIn(shared, t)


if __name__ == "__main__":
    unittest.main()
