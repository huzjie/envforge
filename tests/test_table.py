import unittest

from envforge.utils.table import render_table


class TestTable(unittest.TestCase):
    def test_headers_and_rows(self):
        out = render_table([[1, "中文"]], headers=["a", "b"])
        self.assertIn("a", out)
        self.assertIn("中文", out)
        self.assertIn("-+-", out)

    def test_empty(self):
        self.assertEqual(render_table([]), "")

    def test_aligns(self):
        out = render_table([["x"]], headers=["hhhh"], aligns=["right"])
        self.assertTrue(out.split("\n")[-1].startswith(" "))

    def test_ragged_rows(self):
        out = render_table([["a"], ["b", "c"]], headers=["h1", "h2"])
        self.assertEqual(len(out.split("\n")), 4)


if __name__ == "__main__":
    unittest.main()
