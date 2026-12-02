"""故障注入：把真实网页的坏脾气搬进训练环境。

真实搜索 API 的失败模式是可学习的：限流让你学会缩短查询数、付费墙让你学会换源、
超时让你学会重试而不是重写问题。训练时注入这些故障（而非只在评测时），
策略才会学到「环境不可靠」这件事 —— 这是 DR-Anything 报告里 sim2real 无差距的关键之一。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from ..utils.hashing import fnv1a
from ..utils.rng import seeded


@dataclass
class FaultConfig:
    p_rate_limit: float = 0.0
    p_timeout: float = 0.0
    p_paywall: float = 0.0
    p_notfound: float = 0.0
    per_call_latency_s: float = 0.0
    latency_jitter_s: float = 0.0
    seed: int = 7


class FaultInjector:
    """确定性故障：同一个 (kind, key, tick) 永远得到同一个结果。"""

    def __init__(self, cfg: Optional[FaultConfig] = None) -> None:
        self.cfg = cfg or FaultConfig()
        self.tick = 0
        self.counts = {"rate_limit": 0, "timeout": 0, "paywall": 0, "notfound": 0, "ok": 0}
        self._window = 0
        self._window_count = 0

    def _u01(self, key: str) -> float:
        h = fnv1a(f"{self.cfg.seed}:{key}:{self.tick}", 32)
        return (h % 1_000_000) / 1_000_000.0

    def check(self, kind: str, key: str) -> Optional[str]:
        """返回故障名或 None。kind: search / fetch。"""
        self.tick += 1
        cfg = self.cfg
        # 限流：模拟「窗口内超过 N 次」的粗暴版本，用概率近似
        if kind == "search" and self._u01("rl:" + key) < cfg.p_rate_limit:
            self.counts["rate_limit"] += 1
            return "rate_limit"
        if self._u01("to:" + key) < cfg.p_timeout:
            self.counts["timeout"] += 1
            return "timeout"
        if kind == "fetch" and self._u01("pw:" + key) < cfg.p_paywall:
            self.counts["paywall"] += 1
            return "paywall"
        if kind == "fetch" and self._u01("nf:" + key) < cfg.p_notfound:
            self.counts["notfound"] += 1
            return "notfound"
        self.counts["ok"] += 1
        return None

    def latency(self, base: float) -> float:
        j = self.cfg.latency_jitter_s
        if j <= 0:
            return base
        r = seeded(f"{self.cfg.seed}:lat:{self.tick}").random()
        return base + (r * 2 - 1) * j

    def reset(self) -> None:
        self.tick = 0
        self.counts = {k: 0 for k in self.counts}

    def stats(self) -> dict:
        total = sum(self.counts.values()) or 1
        return {
            "counts": dict(self.counts),
            "failure_rate": round(
                sum(v for k, v in self.counts.items() if k != "ok") / total, 4
            ),
        }
