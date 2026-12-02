"""对齐表格渲染（不依赖 tabulate）。中文按宽度 2 计算。"""
from __future__ import annotations

import unicodedata
from typing import Iterable, List, Sequence


def _w(s: str) -> int:
    n = 0
    for ch in str(s):
        n += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return n


def _pad(s: str, width: int, align: str = "left") -> str:
    gap = width - _w(s)
    if gap <= 0:
        return str(s)
    if align == "right":
        return " " * gap + str(s)
    if align == "center":
        left = gap // 2
        return " " * left + str(s) + " " * (gap - left)
    return str(s) + " " * gap


def render_table(rows: Sequence[Sequence[object]], headers: Sequence[str] | None = None,
                 aligns: Sequence[str] | None = None) -> str:
    data: List[List[str]] = [[str(c) for c in r] for r in rows]
    head = [str(h) for h in headers] if headers else []
    ncol = max([len(head)] + [len(r) for r in data]) if (head or data) else 0
    if ncol == 0:
        return ""
    cols = []
    for i in range(ncol):
        cells = [head[i]] if i < len(head) else []
        cells += [r[i] for r in data if i < len(r)]
        cols.append(max(_w(c) for c in cells) if cells else 0)
    al = list(aligns or ["left"] * ncol)
    while len(al) < ncol:
        al.append("left")

    lines = []
    if head:
        lines.append(" | ".join(_pad(head[i], cols[i], al[i]) for i in range(ncol)))
        lines.append("-+-".join("-" * cols[i] for i in range(ncol)))
    for r in data:
        lines.append(" | ".join(
            _pad(r[i] if i < len(r) else "", cols[i], al[i]) for i in range(ncol)
        ))
    return "\n".join(lines)
