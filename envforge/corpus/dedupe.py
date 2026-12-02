"""近重复检测：64 位 SimHash + 汉明距离分桶。

为什么不用精确去重：语料里同一份公告常被转载多站，正文只差导航和日期。
SimHash 距离 <= threshold 视为同源，保留 authority 最高的那份，其余标 dup_of。
"""
from __future__ import annotations

from typing import Dict, List, Tuple

from ..types import Chunk
from ..utils.hashing import hamming64, simhash64
from ..utils.text import token_set


def cluster(chunks: List[Chunk], threshold: int = 3) -> List[List[int]]:
    """返回近重复簇（下标）。O(n^2) 但语料规模在万级以内完全够用。"""
    hashes = [simhash64(token_set(c.text)) for c in chunks]
    parent = list(range(len(chunks)))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    for i in range(len(chunks)):
        for j in range(i + 1, len(chunks)):
            if hamming64(hashes[i], hashes[j]) <= threshold:
                union(i, j)

    groups: Dict[int, List[int]] = {}
    for i in range(len(chunks)):
        groups.setdefault(find(i), []).append(i)
    return [g for g in groups.values() if len(g) > 1]


def dedupe_chunks(chunks: List[Chunk], threshold: int = 3) -> Tuple[List[Chunk], Dict[str, str]]:
    """去近重，返回 (保留列表, {被删 chunk_id: 保留 chunk_id})。"""
    groups = cluster(chunks, threshold)
    drop: Dict[str, str] = {}
    for g in groups:
        keep = max(g, key=lambda i: (chunks[i].authority, -len(chunks[i].text)))
        for i in g:
            if i != keep:
                drop[chunks[i].chunk_id] = chunks[keep].chunk_id
    kept = [c for c in chunks if c.chunk_id not in drop]
    return kept, drop


def duplicate_rate(chunks: List[Chunk], threshold: int = 3) -> float:
    if not chunks:
        return 0.0
    _, drop = dedupe_chunks(chunks, threshold)
    return len(drop) / len(chunks)
