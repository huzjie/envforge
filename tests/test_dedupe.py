import unittest

from envforge.corpus.dedupe import dedupe_chunks, duplicate_rate
from envforge.types import Chunk


def ck(cid: str, text: str, auth: float = 0.5) -> Chunk:
    return Chunk(cid, cid, f"https://a/{cid}", "t", text, 0, "2026-01-01", "docs", auth)


class TestDedupe(unittest.TestCase):
    def test_exact_dup_removed(self):
        cs = [ck("a", "液冷把 PUE 降到 1.18，显著降低能耗。", 0.9),
              ck("b", "液冷把 PUE 降到 1.18，显著降低能耗。", 0.5)]
        kept, drop = dedupe_chunks(cs, threshold=3)
        self.assertEqual(len(kept), 1)
        self.assertEqual(kept[0].chunk_id, "a")   # 保留 authority 高的
        self.assertIn("b", drop)

    def test_distinct_kept(self):
        cs = [ck("a", "液冷把 PUE 降到 1.18。"), ck("b", "光模块交期缩短到 14 周。")]
        kept, _ = dedupe_chunks(cs, threshold=3)
        self.assertEqual(len(kept), 2)

    def test_rate(self):
        cs = [ck("a", "同一段文本内容重复出现多次用于测试。"),
              ck("b", "同一段文本内容重复出现多次用于测试。")]
        self.assertGreater(duplicate_rate(cs, 3), 0.4)

    def test_empty(self):
        kept, drop = dedupe_chunks([], 3)
        self.assertEqual(kept, [])
        self.assertEqual(drop, {})


if __name__ == "__main__":
    unittest.main()
