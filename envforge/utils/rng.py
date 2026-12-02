"""可复现随机源。所有需要随机的地方都从这里拿，禁止裸 random。"""
from __future__ import annotations

import hashlib
import random
from typing import List, Sequence, TypeVar

T = TypeVar("T")


def seeded(seed: int | str) -> random.Random:
    if isinstance(seed, str):
        h = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]
        seed = int(h, 16)
    return random.Random(seed)


def pick(rng: random.Random, seq: Sequence[T]) -> T:
    return seq[rng.randrange(len(seq))]


def sample(rng: random.Random, seq: Sequence[T], k: int) -> List[T]:
    seq = list(seq)
    if k >= len(seq):
        return seq
    return rng.sample(seq, k)


def weighted_choice(rng: random.Random, items: Sequence[T], weights: Sequence[float]) -> T:
    total = sum(weights)
    if total <= 0:
        return items[rng.randrange(len(items))]
    r = rng.random() * total
    acc = 0.0
    for it, w in zip(items, weights):
        acc += w
        if r <= acc:
            return it
    return items[-1]
