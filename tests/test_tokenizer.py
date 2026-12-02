import unittest

from envforge.index.tokenizer import STOPWORDS, token_overlap, tokenize, tokenize_query


class TestTokenizer(unittest.TestCase):
    def test_english_words(self):
        self.assertIn("liquid", tokenize("liquid cooling"))

    def test_stopwords_removed(self):
        self.assertNotIn("the", tokenize("the cooling"))

    def test_cjk_bigram(self):
        toks = tokenize("光刻机")
        self.assertIn("光刻", toks)
        self.assertIn("刻机", toks)

    def test_single_cjk_char(self):
        self.assertIn("液", tokenize("液"))

    def test_query_dedup(self):
        self.assertEqual(tokenize_query("pue pue 1.18"), ["pue", "1.18"])

    def test_numbers(self):
        self.assertIn("1.18", tokenize("pue 1.18"))

    def test_overlap(self):
        self.assertGreaterEqual(token_overlap("液冷 PUE", "液冷方案 PUE 1.18"), 0.4)

    def test_stopword_set_nonempty(self):
        self.assertIn("的", STOPWORDS)

    def test_empty(self):
        self.assertEqual(tokenize(""), [])


if __name__ == "__main__":
    unittest.main()
