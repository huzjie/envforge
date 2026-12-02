"""快照版本：每次语料更新产生一个 snap-000N，供时点回放与漂移对比。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

from ..errors import EnvironmentError_
from ..utils.hashing import hex64


@dataclass
class Snapshot:
    snapshot_id: str
    as_of: str
    n_chunks: int
    n_docs: int
    checksum: str
    created: str = ""
    parent: str = ""
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "as_of": self.as_of,
            "n_chunks": self.n_chunks,
            "n_docs": self.n_docs,
            "checksum": self.checksum,
            "created": self.created,
            "parent": self.parent,
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, d: Dict[str, Any]) -> "Snapshot":
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})


class SnapshotRegistry:
    """线性快照链，用来回答「这个环境在某个时点长什么样」。"""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.snapshots: List[Snapshot] = []
        if self.path.exists():
            self._load()

    def _load(self) -> None:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        self.snapshots = [Snapshot.from_dict(d) for d in data.get("snapshots", [])]

    def save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(
            json.dumps({"snapshots": [s.to_dict() for s in self.snapshots]},
                       ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def add(self, as_of: str, n_chunks: int, n_docs: int, checksum: str,
            notes: str = "") -> Snapshot:
        parent = self.snapshots[-1].snapshot_id if self.snapshots else ""
        sid = f"snap-{len(self.snapshots) + 1:04d}"
        snap = Snapshot(snapshot_id=sid, as_of=as_of, n_chunks=n_chunks, n_docs=n_docs,
                        checksum=checksum, parent=parent, notes=notes)
        self.snapshots.append(snap)
        return snap

    def latest(self) -> Optional[Snapshot]:
        return self.snapshots[-1] if self.snapshots else None

    def at(self, as_of: str) -> Optional[Snapshot]:
        """返回 as_of 时点之前最新的一条快照。"""
        cands = [s for s in self.snapshots if s.as_of <= as_of]
        return cands[-1] if cands else None

    def diff(self, a: str, b: str) -> Dict[str, Any]:
        sa = next((s for s in self.snapshots if s.snapshot_id == a), None)
        sb = next((s for s in self.snapshots if s.snapshot_id == b), None)
        if not sa or not sb:
            raise EnvironmentError_(f"快照不存在: {a} / {b}")
        return {
            "from": a,
            "to": b,
            "delta_chunks": sb.n_chunks - sa.n_chunks,
            "delta_docs": sb.n_docs - sa.n_docs,
            "checksum_changed": sa.checksum != sb.checksum,
            "days": _days_between(sa.as_of, sb.as_of),
        }


def _days_between(a: str, b: str) -> int:
    ya, ma, da = (int(x) for x in a.split("-")[:3])
    yb, mb, db = (int(x) for x in b.split("-")[:3])
    return (yb - ya) * 365 + (mb - ma) * 30 + (db - da)
