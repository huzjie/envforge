import tempfile
import unittest
from pathlib import Path

from envforge.errors import IndexError_
from envforge.index.store import IndexStore


class TestStore(unittest.TestCase):
    def test_roundtrip(self):
        from tests.fixtures import small_index

        chunks, _ = small_index()
        with tempfile.TemporaryDirectory() as td:
            store = IndexStore(td)
            store.save(chunks, "s1")
            loaded = store.load("s1")
            self.assertEqual(len(loaded), len(chunks))
            self.assertEqual(loaded[0].chunk_id, chunks[0].chunk_id)

    def test_verify(self):
        from tests.fixtures import small_index

        chunks, _ = small_index()
        with tempfile.TemporaryDirectory() as td:
            store = IndexStore(td)
            store.save(chunks, "s1")
            self.assertTrue(store.verify("s1"))

    def test_manifest(self):
        from tests.fixtures import small_index

        chunks, _ = small_index()
        with tempfile.TemporaryDirectory() as td:
            store = IndexStore(td)
            store.save(chunks, "s1", extra={"note": "x"})
            man = store.manifest("s1")
            self.assertEqual(man["n_chunks"], 3)
            self.assertEqual(man["note"], "x")

    def test_missing_raises(self):
        with tempfile.TemporaryDirectory() as td:
            store = IndexStore(td)
            with self.assertRaises(IndexError_):
                store.load("nope")

    def test_list_snapshots(self):
        from tests.fixtures import small_index

        chunks, _ = small_index()
        with tempfile.TemporaryDirectory() as td:
            store = IndexStore(td)
            store.save(chunks, "a")
            store.save(chunks, "b")
            self.assertEqual(store.list_snapshots(), ["a", "b"])

    def test_open_index(self):
        from tests.fixtures import small_index

        chunks, _ = small_index()
        with tempfile.TemporaryDirectory() as td:
            store = IndexStore(td)
            store.save(chunks, "a")
            idx = store.open_index("a")
            self.assertEqual(idx.size, 3)


if __name__ == "__main__":
    unittest.main()
