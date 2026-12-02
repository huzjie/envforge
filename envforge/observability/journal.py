"""事件 journal：JSONL 落盘，可回放分析。"""
from __future__ import annotations

import time
from pathlib import Path
from typing import Dict, List, Optional

from ..utils.jsonl import append_jsonl, load_jsonl


class Journal:
    def __init__(self, path: Optional[str | Path] = None) -> None:
        self.path = Path(path) if path else None
        self.events: List[Dict] = []

    def log(self, kind: str, **fields) -> Dict:
        ev = {"ts": round(time.time(), 3), "kind": kind, **fields}
        self.events.append(ev)
        if self.path:
            append_jsonl(self.path, ev)
        return ev

    def kinds(self) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for e in self.events:
            out[e["kind"]] = out.get(e["kind"], 0) + 1
        return out

    def load(self) -> List[Dict]:
        if not self.path or not self.path.exists():
            return []
        self.events = load_jsonl(self.path)
        return self.events
