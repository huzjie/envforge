"""评测指标。全部纯函数，不依赖 numpy。"""
from __future__ import annotations

import math
from typing import List, Sequence


def mean(xs: Sequence[float]) -> float:
    return sum(xs) / len(xs) if xs else 0.0


def stdev(xs: Sequence[float]) -> float:
    if len(xs) < 2:
        return 0.0
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def percentile(xs: Sequence[float], p: float) -> float:
    if not xs:
        return 0.0
    s = sorted(xs)
    k = max(0, min(len(s) - 1, int(round((p / 100.0) * (len(s) - 1)))))
    return s[k]


def pass_at_k(n: int, c: int, k: int) -> float:
    """无偏 pass@k 估计：1 - C(n-c, k) / C(n, k)。n 为采样数，c 为通过数。"""
    if k <= 0 or n <= 0:
        return 0.0
    k = min(k, n)
    c = max(0, min(c, n))
    if n - c < k:
        return 1.0
    # C(n-c, k) / C(n, k) 展开成 k 项连乘，避免大数阶乘溢出
    num = 1.0
    for i in range(n - c - k + 1, n - c + 1):
        num *= i
    den = 1.0
    for i in range(n - k + 1, n + 1):
        den *= i
    if den == 0:
        return 0.0
    return max(0.0, min(1.0, 1.0 - num / den))


def recall_at_k(ranked_doc_ids: Sequence[str], gold: Sequence[str], k: int) -> float:
    if not gold:
        return 0.0
    top = set(ranked_doc_ids[:k])
    return len(top & set(gold)) / len(set(gold))


def mrr(ranked_doc_ids: Sequence[str], gold: Sequence[str]) -> float:
    gs = set(gold)
    for i, d in enumerate(ranked_doc_ids, 1):
        if d in gs:
            return 1.0 / i
    return 0.0


def hit_rate(hits: Sequence[bool]) -> float:
    return sum(1 for h in hits if h) / len(hits) if hits else 0.0


def ci95(xs: Sequence[float]) -> tuple[float, float]:
    """正态近似 95% 置信区间（样本量 >= 5 才输出区间）。"""
    if len(xs) < 5:
        return (0.0, 0.0)
    m = mean(xs)
    se = stdev(xs) / math.sqrt(len(xs))
    return (round(m - 1.96 * se, 4), round(m + 1.96 * se, 4))
