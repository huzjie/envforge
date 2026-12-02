import unittest

from envforge.agents.protocol import (ACTION_SCHEMA, TOOL_SPECS, estimate_tokens,
                                      format_observation, parse_action)


class TestProtocol(unittest.TestCase):
    def test_tool_specs(self):
        names = {t["function"]["name"] for t in TOOL_SPECS}
        self.assertEqual(names, {"search", "fetch", "finish"})

    def test_parse_json_block(self):
        a = parse_action('```json\n{"tool": "search", "args": {"query": "x"}}\n```')
        self.assertEqual(a["tool"], "search")

    def test_parse_bare_json(self):
        a = parse_action('{"tool": "fetch", "args": {"url": "u"}}')
        self.assertEqual(a["args"]["url"], "u")

    def test_parse_invalid(self):
        self.assertIsNone(parse_action("no json here"))

    def test_parse_tool_shorthand(self):
        a = parse_action("tool:search:液冷")
        self.assertEqual(a["tool"], "search")

    def test_format_search(self):
        s = format_observation("search", {"ok": True, "results": [
            {"position": 1, "title": "T", "url": "u", "published": "2026-01-01", "snippet": "snip"}]})
        self.assertIn("T", s)

    def test_format_error(self):
        s = format_observation("search", {"ok": False, "error": "429"})
        self.assertIn("429", s)

    def test_truncation(self):
        s = format_observation("fetch", {"ok": True, "content": "x" * 5000}, max_chars=100)
        self.assertLess(len(s), 200)

    def test_estimate_tokens_cn(self):
        self.assertGreater(estimate_tokens("中文十个字符测试一下"), 3)

    def test_estimate_tokens_empty(self):
        self.assertEqual(estimate_tokens(""), 0)

    def test_schema_present(self):
        self.assertIn("tool", ACTION_SCHEMA)


if __name__ == "__main__":
    unittest.main()
