import tempfile
import unittest
from pathlib import Path

from envforge.errors import EnvironmentError_
from envforge.index.versioning import SnapshotRegistry


class TestVersioning(unittest.TestCase):
    def test_add_and_latest(self):
        with tempfile.TemporaryDirectory() as td:
            reg = SnapshotRegistry(Path(td) / "reg.json")
            s1 = reg.add("2026-01-01", 10, 2, "abc")
            s2 = reg.add("2026-02-01", 12, 2, "def")
            self.assertEqual(s1.snapshot_id, "snap-0001")
            self.assertEqual(s2.parent, "snap-0001")
            self.assertEqual(reg.latest().snapshot_id, "snap-0002")

    def test_at(self):
        with tempfile.TemporaryDirectory() as td:
            reg = SnapshotRegistry(Path(td) / "reg.json")
            reg.add("2026-01-01", 10, 2, "a")
            reg.add("2026-03-01", 12, 2, "b")
            self.assertEqual(reg.at("2026-02-15").snapshot_id, "snap-0001")
            self.assertIsNone(reg.at("2025-01-01"))

    def test_diff(self):
        with tempfile.TemporaryDirectory() as td:
            reg = SnapshotRegistry(Path(td) / "reg.json")
            reg.add("2026-01-01", 10, 2, "a")
            reg.add("2026-02-01", 15, 3, "b")
            d = reg.diff("snap-0001", "snap-0002")
            self.assertEqual(d["delta_chunks"], 5)
            self.assertTrue(d["checksum_changed"])

    def test_diff_missing(self):
        with tempfile.TemporaryDirectory() as td:
            reg = SnapshotRegistry(Path(td) / "reg.json")
            with self.assertRaises(EnvironmentError_):
                reg.diff("snap-0001", "snap-9999")

    def test_persist(self):
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "reg.json"
            reg = SnapshotRegistry(p)
            reg.add("2026-01-01", 10, 2, "a")
            reg.save()
            reg2 = SnapshotRegistry(p)
            self.assertEqual(len(reg2.snapshots), 1)


if __name__ == "__main__":
    unittest.main()
