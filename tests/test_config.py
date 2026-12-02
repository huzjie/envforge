import unittest

from envforge.config import DEFAULTS, dig, dump_config, load_config, parse_yaml
from envforge.errors import ConfigError


class TestConfig(unittest.TestCase):
    def test_scalars(self):
        c = parse_yaml("a: 1\nb: 0.5\nc: true\nd: text\ne: [1, 2, 3]")
        self.assertEqual(c["a"], 1)
        self.assertAlmostEqual(c["b"], 0.5)
        self.assertIs(c["c"], True)
        self.assertEqual(c["d"], "text")
        self.assertEqual(c["e"], [1, 2, 3])

    def test_nested_and_lists(self):
        c = parse_yaml("a:\n  b:\n    - x\n    - y\n  c: 2\n")
        self.assertEqual(c["a"]["b"], ["x", "y"])
        self.assertEqual(c["a"]["c"], 2)

    def test_comments_ignored(self):
        c = parse_yaml("# top\na: 1  # inline\n")
        self.assertEqual(c["a"], 1)

    def test_quoted_hash_kept(self):
        c = parse_yaml('a: "v # not comment"\n')
        self.assertEqual(c["a"], "v # not comment")

    def test_tab_indent_rejected(self):
        with self.assertRaises(ConfigError):
            parse_yaml("a:\n\tb: 1\n")

    def test_missing_colon_rejected(self):
        with self.assertRaises(ConfigError):
            parse_yaml("just_a_line\n")

    def test_dig(self):
        cfg = {"web": {"as_of": "2026-12-01"}}
        self.assertEqual(dig(cfg, "web.as_of"), "2026-12-01")
        self.assertEqual(dig(cfg, "web.none", "x"), "x")

    def test_defaults_present(self):
        cfg = load_config()
        for k in ("corpus", "index", "web", "questions", "agent", "rl", "cost"):
            self.assertIn(k, cfg)
        self.assertEqual(cfg["web"]["as_of"], DEFAULTS["web"]["as_of"])

    def test_dump_roundtrip(self):
        cfg = load_config()
        text = dump_config(cfg)
        self.assertIn("corpus:", text)
        again = parse_yaml(text)
        self.assertEqual(again["index"]["k1"], cfg["index"]["k1"])


if __name__ == "__main__":
    unittest.main()
