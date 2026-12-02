"""难度估计：跳数为主，干扰密度与数值密度为辅，输出 0~1。

用于课程学习排序 —— 先单跳、少干扰、整数答案，再逐步加难。
"""
from __future__ import annotations

from typing import Sequence

from ..index.inverted import BM25Index


def estimate_difficulty(question: str, hops: int, n_entities: int,
                        index: BM25Index | None = None, as_of: str | None = None,
                        top_k: int = 10, n_values: int = 1) -> float:
    d = 0.0
    d += min(0.45, 0.22 * max(0, hops - 1))          # 跳数是主因
    d += min(0.2, 0.05 * max(0, n_entities - 1))      # 涉及实体越多越难
    d += min(0.24, 0.06 * max(0, n_values - 1))       # 要答的数值越多越难
    if len(question) > 40:
        d += 0.1
    if index is not None:
        hits = index.search(question, top_k=top_k, as_of=as_of)
        # 首位分数越低，说明检索越难定位；取倒数做归一
        if hits:
            d += max(0.0, 0.15 * (1.0 - min(1.0, hits[0].score / 12.0)))
        else:
            d += 0.15
    return round(min(1.0, d), 4)


def bucket(difficulty: float) -> str:
    if difficulty < 0.3:
        return "easy"
    if difficulty < 0.6:
        return "medium"
    return "hard"


def order_by_difficulty(items: Sequence, key=lambda x: x.difficulty):
    return sorted(items, key=key)
