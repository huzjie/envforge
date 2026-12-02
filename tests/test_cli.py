import tempfile
import unittest
from pathlib import Path

from envforge.cli import build_parser, main


class TestCli(unittest.TestCase):
    def test_version(self):
        self.assertEqual(main(["version"]), 0)

    def test_parser_help(self):
        p = build_parser()
        self.assertIsNotNone(p)

    def test_doctor_passes(self):
        self.assertEqual(main(["doctor"]), 0)

    def test_build_index(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(main(["build-index", "--out", str(Path(td) / "idx")]), 0)
            self.assertTrue((Path(td) / "idx" / "default" / "chunks.jsonl").exists())

    def test_gen_questions(self):
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "q.jsonl"
            self.assertEqual(main(["gen-questions", "--out", str(out)]), 0)
            self.assertTrue(out.exists())

    def test_run(self):
        self.assertEqual(main(["run"]), 0)

    def test_eval(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(main(["eval", "--out", str(Path(td) / "r.md")]), 0)


if __name__ == "__main__":
    unittest.main()
