"""指标注册表：counter / gauge / histogram，纯内存，导出 JSON 给 /metrics。"""
from __future__ import annotations

from typing import Dict, List


class MetricsRegistry:
    def __init__(self) -> None:
        self.counters: Dict[str, float] = {}
        self.gauges: Dict[str, float] = {}
        self.histograms: Dict[str, List[float]] = {}

    def incr(self, name: str, v: float = 1.0) -> None:
        self.counters[name] = self.counters.get(name, 0.0) + v

    def set(self, name: str, v: float) -> None:
        self.gauges[name] = float(v)

    def observe(self, name: str, v: float) -> None:
        self.histograms.setdefault(name, []).append(float(v))

    def summary(self) -> Dict[str, Dict[str, float]]:
        out: Dict[str, Dict[str, float]] = {}
        for name, xs in self.histograms.items():
            if not xs:
                continue
            s = sorted(xs)
            out[name] = {
                "count": float(len(xs)),
                "sum": round(sum(xs), 6),
                "mean": round(sum(xs) / len(xs), 6),
                "p50": round(s[len(s) // 2], 6),
                "p90": round(s[min(len(s) - 1, int(len(s) * 0.9))], 6),
                "max": round(s[-1], 6),
            }
        return {"counters": dict(self.counters), "gauges": dict(self.gauges),
                "histograms": out}

    def reset(self) -> None:
        self.counters.clear()
        self.gauges.clear()
        self.histograms.clear()
