import unittest

from envforge.questions.seed import extract_entities, extract_facts, mask_values
from tests.fixtures import build


class TestFacts(unittest.TestCase):
    def test_extract_facts(self):
        chunks, _, _ = build()
        total = sum(len(extract_facts(c)) for c in chunks)
        self.assertGreater(total, 10)

    def test_mask_values(self):
        masked, values = mask_values("单卡典型功耗 700W，峰值 850W。")
        self.assertEqual(values, ["700W", "850W"])
        self.assertNotIn("700W", masked)
        self.assertIn("（ ）", masked)

    def test_no_values(self):
        masked, values = mask_values("这里没有任何数字。")
        self.assertEqual(values, [])
        self.assertEqual(masked, "这里没有任何数字。")

    def test_entities(self):
        ents = extract_entities("星桥 XQ-900 与沧澜数据")
        self.assertTrue(any("XQ-900" in e for e in ents))

    def test_fact_has_attribute(self):
        chunks, _, _ = build()
        for c in chunks:
            for f in extract_facts(c):
                self.assertTrue(f.attribute)
                self.assertTrue(f.values)
                break


if __name__ == "__main__":
    unittest.main()
