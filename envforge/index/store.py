"""索引落盘：chunks.jsonl + manifest.json，可直接被 BM25Index 重建。

不存倒排表的原因：倒排表是可重建的派生物，存它会让快照体积翻几倍，
而重建 10k chunk 只需 ~0.3s，加载器优先保证「可读、可 diff、可审计」。
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..errors import IndexError_
from ..types import Chunk
from ..utils.hashing import hex64
from ..utils.jsonl import read_jsonl, write_jsonl
from .inverted import BM25Index


class IndexStore:
    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ #
    def save(self, chunks: List[Chunk], name: str = "default", extra: Optional[Dict[str, Any]] = None) -> Path:
        d = self.root / name
        d.mkdir(parents=True, exist_ok=True)
        n = write_jsonl(d / "chunks.jsonl", (c.to_dict() for c in chunks))
        manifest = {
            "name": name,
            "n_chunks": n,
            "n_docs": len({c.doc_id for c in chunks}),
            "checksum": self.checksum(chunks),
            "dates": sorted({c.published for c in chunks})[:1] + sorted({c.published for c in chunks})[-1:],
        }
        if extra:
            manifest.update(extra)
        (d / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return d

    def load(self, name: str = "default") -> List[Chunk]:
        p = self.root / name / "chunks.jsonl"
        if not p.exists():
            raise IndexError_(f"索引快照不存在: {p}")
        return [Chunk.from_dict(d) for d in read_jsonl(p)]

    def manifest(self, name: str = "default") -> Dict[str, Any]:
        p = self.root / name / "manifest.json"
        if not p.exists():
            raise IndexError_(f"manifest 不存在: {p}")
        return json.loads(p.read_text(encoding="utf-8"))

    def open_index(self, name: str = "default", k1: float = 1.2, b: float = 0.75) -> BM25Index:
        idx = BM25Index(k1=k1, b=b)
        idx.add_many(self.load(name))
        return idx

    # ------------------------------------------------------------------ #
    @staticmethod
    def checksum(chunks: List[Chunk]) -> str:
        h = hex64("|".join(sorted(c.chunk_id for c in chunks)), 16)
        return h

    def verify(self, name: str = "default") -> bool:
        chunks = self.load(name)
        man = self.manifest(name)
        return man.get("checksum") == self.checksum(chunks) and man.get("n_chunks") == len(chunks)

    def list_snapshots(self) -> List[str]:
        return sorted(p.name for p in self.root.iterdir() if (p / "manifest.json").exists())
