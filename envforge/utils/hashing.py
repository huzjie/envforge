"""哈希工具：FNV-1a 与 64 位 SimHash（近重复检测）。"""
from __future__ import annotations

from typing import Iterable, List

_MASK = (1 << 64) - 1
_FNV_OFFSET = 0xCBF29CE484222325
_FNV_PRIME = 0x100000001B3


def fnv1a(text: str, bits: int = 64) -> int:
    h = _FNV_OFFSET
    for b in text.encode("utf-8"):
        h ^= b
        h = (h * _FNV_PRIME) & _MASK
    if bits < 64:
        return h & ((1 << bits) - 1)
    return h


def hex64(text: str, width: int = 16) -> str:
    return f"{fnv1a(text, 64):016x}"[:width]


def simhash64(tokens: Iterable[str]) -> int:
    """经典 SimHash：每个特征取 64 位哈希，按位加权求和后二值化。"""
    vec: List[int] = [0] * 64
    toks = list(tokens)
    if not toks:
        return 0
    for tok in toks:
        h = fnv1a(tok, 64)
        for i in range(64):
            if h >> i & 1:
                vec[i] += 1
            else:
                vec[i] -= 1
    out = 0
    for i in range(64):
        if vec[i] > 0:
            out |= 1 << i
    return out


def hamming64(a: int, b: int) -> int:
    x = (a ^ b) & _MASK
    count = 0
    while x:
        x &= x - 1
        count += 1
    return count
