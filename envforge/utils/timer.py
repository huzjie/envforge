"""计时器。模拟环境里同时需要「真实耗时」与「模拟耗时」。"""
from __future__ import annotations

import time
from typing import Optional


class Stopwatch:
    def __init__(self) -> None:
        self._t0 = time.perf_counter()
        self._marks: dict = {}

    def lap(self, name: str) -> float:
        now = time.perf_counter()
        self._marks[name] = now - self._t0
        return self._marks[name]

    @property
    def elapsed(self) -> float:
        return time.perf_counter() - self._t0

    def mark(self, name: str) -> float:
        return self.lap(name)

    def delta(self, a: str, b: str) -> float:
        return abs(self._marks.get(b, 0.0) - self._marks.get(a, 0.0))

    def to_dict(self) -> dict:
        d = dict(self._marks)
        d["total"] = round(self.elapsed, 6)
        return d


class VirtualClock:
    """虚拟时间：不睡觉也能把 latency 记进账。"""

    def __init__(self, start: float = 0.0) -> None:
        self.now = start

    def tick(self, seconds: float) -> float:
        self.now += max(0.0, seconds)
        return self.now

    def reset(self, start: Optional[float] = None) -> None:
        self.now = 0.0 if start is None else start
