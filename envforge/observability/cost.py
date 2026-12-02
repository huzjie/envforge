"""成本模型：把「本地检索」与「为每次搜索付费」的账算清楚。

关键洞察（也是 DR-Anything 那组数字的来源）：
  一次深度研究 rollout 动辄 100+ 次搜索，一次训练跑 10^7 次查询，
  单次查询 0.0005 美元看似微不足道，乘起来就是 5000 美元；
  本地环境把边际成本压到近零，真正的成本变成「一次性建环境」。
所以评测必须同时报「单次成本」和「一次训练跑的总成本」，只报前者会严重低估差距。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Optional


@dataclass
class CostModel:
    live_usd_per_search: float = 0.0005
    live_latency_s: float = 186.0
    sim_usd_per_search: float = 0.000002
    sim_latency_s: float = 0.8
    build_cost_usd: float = 17.52

    def compare(self, n_queries: int, n_corpus_docs: int = 1000,
                include_build_cost: bool = True) -> Dict[str, object]:
        live = self.live_usd_per_search * n_queries
        sim = (self.build_cost_usd if include_build_cost else 0.0) + self.sim_usd_per_search * n_queries
        live_t = self.live_latency_s * n_queries
        sim_t = self.sim_latency_s * n_queries
        break_even = (self.build_cost_usd / (self.live_usd_per_search - self.sim_usd_per_search)
                      if self.live_usd_per_search > self.sim_usd_per_search else float("inf"))
        return {
            "n_queries": n_queries,
            "live_usd": round(live, 2),
            "sim_usd": round(sim, 2),
            "saving_usd": round(live - sim, 2),
            "saving_ratio": round(1 - sim / live, 6) if live else 0.0,
            "live_hours": round(live_t / 3600, 2),
            "sim_hours": round(sim_t / 3600, 2),
            "speedup": round(live_t / sim_t, 2) if sim_t else 0.0,
            "break_even_queries": int(break_even) if break_even != float("inf") else None,
            "n_corpus_docs": n_corpus_docs,
        }

    def per_rollout(self, searches_per_rollout: int = 120) -> Dict[str, object]:
        # 单次 rollout 不该背「建环境」的一次性成本，否则账会算出负收益
        return self.compare(searches_per_rollout, include_build_cost=False)

    def training_run(self, rollouts: int = 80_000, searches_per_rollout: int = 120) -> Dict[str, object]:
        return self.compare(rollouts * searches_per_rollout)


@dataclass
class SearchCostReport:
    """从环境账本反推「等价真实成本」，用于评测报告的对照列。"""

    ledger_cost_usd: float
    searches: int
    live_usd_per_search: float = 0.0005

    @property
    def equivalent_live_usd(self) -> float:
        return round(self.searches * self.live_usd_per_search, 4)

    def to_dict(self) -> Dict[str, object]:
        return {
            "searches": self.searches,
            "sim_cost_usd": round(self.ledger_cost_usd, 6),
            "equivalent_live_usd": self.equivalent_live_usd,
            "saving_ratio": (round(1 - self.ledger_cost_usd / self.equivalent_live_usd, 6)
                             if self.equivalent_live_usd else 0.0),
        }
