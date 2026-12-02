import unittest

from envforge.utils.text import (has_cjk, jaccard, normalize_ws, slugify,
                                 split_sentences, token_set, truncate)


class TestText(unittest.TestCase):
    def test_normalize(self):
        self.assertEqual(normalize_ws("  a   b \n\n\n c "), "a b\n\nc")

    def test_normalize_idempotent(self):
        s = "a  b\u3000c"
        self.assertEqual(normalize_ws(normalize_ws(s)), normalize_ws(s))

    def test_slugify(self):
        self.assertEqual(slugify("Hello World!"), "hello-world")
        self.assertEqual(slugify("中文"), "doc")

    def test_truncate(self):
        self.assertEqual(truncate("abcdef", 3), "ab…")
        self.assertEqual(truncate("abc", 10), "abc")

    def test_split_sentences_cn(self):
        s = split_sentences("第一句。第二句！第三句？")
        self.assertEqual(len(s), 3)

    def test_split_sentences_empty(self):
        self.assertEqual(split_sentences(""), [])

    def test_has_cjk(self):
        self.assertTrue(has_cjk("中文"))
        self.assertFalse(has_cjk("abc"))

    def test_token_set(self):
        t = token_set("PUE 1.18 与 液冷")
        self.assertIn("pue", t)
        self.assertIn("液", t)

    def test_jaccard(self):
        self.assertEqual(jaccard(["a", "b"], ["a", "b"]), 1.0)
        self.assertEqual(jaccard([], []), 1.0)
        self.assertEqual(jaccard(["a"], []), 0.0)

    def test_no_trailing_space(self):
        self.assertFalse(normalize_ws("a   \n").endswith(" "))


if __name__ == "__main__":
    unittest.main()
