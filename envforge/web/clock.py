"""模拟时钟：环境有「当前时点」，决定哪些文档可见。

设计要点：训练环境必须能回到过去某个时点（as_of），否则模型会看到问题答案的
未来版本，评测虚高。时钟只做日期算术，不依赖系统时间，保证可复现。
"""
from __future__ import annotations

from typing import Tuple


def _to_days(date: str) -> int:
    y, m, d = (int(x) for x in date.split("-")[:3])
    return y * 365 + m * 30 + d


def _from_days(days: int) -> str:
    y = days // 365
    rem = days - y * 365
    m = max(1, min(12, rem // 30))
    d = max(1, min(28, rem - m * 30))
    return f"{y:04d}-{m:02d}-{d:02d}"


class SimClock:
    def __init__(self, current: str = "2026-12-01", start: str = "2026-01-01") -> None:
        self.start = start
        self.current = current

    @property
    def as_of(self) -> str:
        return self.current

    def advance(self, days: int) -> str:
        self.current = _from_days(_to_days(self.current) + int(days))
        return self.current

    def reset(self, date: str | None = None) -> str:
        self.current = date or self.start
        return self.current

    def elapsed_days(self) -> int:
        return _to_days(self.current) - _to_days(self.start)

    def at(self, date: str) -> "SimClock":
        return SimClock(current=date, start=self.start)

    def to_dict(self) -> dict:
        return {"start": self.start, "current": self.current, "elapsed_days": self.elapsed_days()}

    @staticmethod
    def valid(date: str) -> bool:
        parts = date.split("-")
        if len(parts) != 3 or not all(p.isdigit() for p in parts):
            return False
        y, m, d = (int(p) for p in parts)
        return 2000 <= y <= 2100 and 1 <= m <= 12 and 1 <= d <= 31
