"""内容漂移：同一 URL 在不同快照里内容会变。

真实网页会改数字、改结论、下架。如果训练环境是静态的，模型会学到
「抓一次就够」；漂移让它必须重复抓取并核对时间戳。

实现保持「可解释」：只对数字与版本号做确定性替换，并标记 drift=True，
不做语义改写（否则 rubric 会失效）。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Tuple

from ..types import Chunk
from ..utils.rng import seeded

_NUM = re.compile(r"\b(\d{1,4}(?:\.\d{1,2})?)\b")


@dataclass
class DriftConfig:
    fraction: float = 0.2
    magnitude: float = 0.15
    drop_fraction: float = 0.0
    seed: int = 7


class DriftEngine:
    def __init__(self, cfg: DriftConfig | None = None) -> None:
        self.cfg = cfg or DriftConfig()
        self.history: List[dict] = []

    def mutate(self, chunks: List[Chunk], as_of: str, round_no: int = 1) -> Tuple[List[Chunk], int]:
        """返回 (新 chunk 列表, 被改动条数)。不改 chunk_id，便于追踪同一条内容的变化。"""
        rng = seeded(f"{self.cfg.seed}:{as_of}:{round_no}")
        out: List[Chunk] = []
        changed = 0
        for c in chunks:
            if rng.random() >= self.cfg.fraction:
                out.append(c)
                continue
            new_text = self._perturb(c.text, rng)
            if new_text == c.text:
                out.append(c)
                continue
            changed += 1
            out.append(Chunk(
                chunk_id=c.chunk_id, doc_id=c.doc_id, url=c.url, title=c.title,
                text=new_text, position=c.position, published=as_of,
                source=c.source, authority=c.authority, section=c.section,
            ))
        self.history.append({"as_of": as_of, "round": round_no,
                             "changed": changed, "total": len(chunks)})
        return out, changed

    def _perturb(self, text: str, rng) -> str:
        def repl(m: re.Match) -> str:
            raw = m.group(1)
            try:
                val = float(raw)
            except ValueError:
                return raw
            if val < 10:
                return raw
            factor = 1.0 + (rng.random() * 2 - 1) * self.cfg.magnitude
            new = val * factor
            if "." in raw:
                return f"{new:.1f}"
            return str(int(round(new)))
        return _NUM.sub(repl, text)

    def stats(self) -> dict:
        total = sum(h["changed"] for h in self.history)
        n = sum(h["total"] for h in self.history)
        return {
            "rounds": len(self.history),
            "changed": total,
            "total_seen": n,
            "change_rate": round(total / n, 4) if n else 0.0,
        }
