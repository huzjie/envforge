"""模拟搜索环境：把索引、时钟、故障、漂移、成本计费合成一个可调用的「网页」。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

from ..index.inverted import BM25Index
from ..index.snippet import make_snippet
from ..types import Chunk, FetchResult, SearchResult
from .clock import SimClock
from .drift import DriftEngine
from .faults import FaultInjector
from .serp import build_serp


@dataclass
class EnvConfig:
    top_k: int = 10
    snippet_width: int = 240
    distractors: int = 3
    search_latency_s: float = 0.8
    search_cost_usd: float = 0.000002
    fetch_latency_s: float = 0.6
    fetch_cost_usd: float = 0.000001
    seed: int = 7
    max_calls: int = 100000


@dataclass
class EnvLedger:
    searches: int = 0
    fetches: int = 0
    cost_usd: float = 0.0
    latency_s: float = 0.0
    failures: int = 0
    cache_hits: int = 0
    _cache: Dict[str, List[SearchResult]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, object]:
        return {
            "searches": self.searches,
            "fetches": self.fetches,
            "cost_usd": round(self.cost_usd, 8),
            "latency_s": round(self.latency_s, 3),
            "failures": self.failures,
            "cache_hits": self.cache_hits,
        }


class SearchEnvironment:
    def __init__(self, chunks: List[Chunk], index: Optional[BM25Index] = None,
                 clock: Optional[SimClock] = None, faults: Optional[FaultInjector] = None,
                 cfg: Optional[EnvConfig] = None) -> None:
        self.cfg = cfg or EnvConfig()
        self.index = index or BM25Index().add_many(chunks)
        self.clock = clock or SimClock()
        self.faults = faults or FaultInjector()
        self.ledger = EnvLedger()
        self._chunks = list(chunks)

    # ------------------------------------------------------------------ #
    def search(self, query: str, top_k: Optional[int] = None) -> Dict[str, object]:
        self.ledger.searches += 1
        if self.ledger.searches > self.cfg.max_calls:
            self.ledger.failures += 1
            return {"ok": False, "error": "budget_exhausted", "results": []}

        key = f"{self.clock.as_of}:{query}"
        if key in self.ledger._cache:
            self.ledger.cache_hits += 1
            results = self.ledger._cache[key]
            self.ledger.latency_s += 0.01
            return {"ok": True, "cached": True, "results": [r.to_dict() for r in results], "error": ""}

        fault = self.faults.check("search", query)
        lat = self.cfg.search_latency_s + self.faults.latency(0.0)
        if fault == "rate_limit":
            self.ledger.failures += 1
            self.ledger.latency_s += 2.0
            return {"ok": False, "error": "429 rate_limited",
                    "hint": "退避后重试，或减少查询次数", "results": []}
        if fault == "timeout":
            self.ledger.failures += 1
            self.ledger.latency_s += 30.0
            return {"ok": False, "error": "504 timeout", "results": []}

        results = build_serp(
            self.index, query, clock=self.clock,
            top_k=top_k or self.cfg.top_k,
            snippet_width=self.cfg.snippet_width,
            distractors=self.cfg.distractors,
            seed=self.cfg.seed,
        )
        self.ledger._cache[key] = results
        self.ledger.cost_usd += self.cfg.search_cost_usd
        self.ledger.latency_s += lat
        return {"ok": True, "cached": False, "error": "",
                "results": [r.to_dict() for r in results]}

    def fetch(self, url: str) -> Dict[str, object]:
        self.ledger.fetches += 1
        self.ledger.latency_s += self.cfg.fetch_latency_s
        fault = self.faults.check("fetch", url)
        if fault == "paywall":
            self.ledger.failures += 1
            return {"ok": False, "status": 402, "error": "paywall",
                    "content": "", "url": url}
        if fault == "notfound":
            self.ledger.failures += 1
            return {"ok": False, "status": 404, "error": "not_found",
                    "content": "", "url": url}
        if fault == "timeout":
            self.ledger.failures += 1
            self.ledger.latency_s += 30.0
            return {"ok": False, "status": 504, "error": "timeout",
                    "content": "", "url": url}

        rows = self.index.by_url(url)
        if not rows:
            self.ledger.failures += 1
            return {"ok": False, "status": 404, "error": "not_found", "content": "", "url": url}

        visible = [c for c in rows if c.published <= self.clock.as_of] or rows
        content = "\n\n".join(c.text for c in visible)
        self.ledger.cost_usd += self.cfg.fetch_cost_usd
        return {
            "ok": True, "status": 200, "error": "", "url": url,
            "title": visible[0].title, "published": visible[0].published,
            "content": content,
        }

    # ------------------------------------------------------------------ #
    def advance(self, days: int, drift: Optional[DriftEngine] = None) -> Dict[str, object]:
        """推进时点；给了 drift 引擎就同时把内容改动落回索引。"""
        before = self.clock.as_of
        self.clock.advance(days)
        info: Dict[str, object] = {"from": before, "to": self.clock.as_of, "changed": 0}
        if drift is not None:
            new_chunks, changed = drift.mutate(self._chunks, self.clock.as_of)
            if changed:
                self._chunks = new_chunks
                self.index = BM25Index(k1=self.index.k1, b=self.index.b).add_many(new_chunks)
            info["changed"] = changed
        self.ledger._cache.clear()
        return info

    def stats(self) -> Dict[str, object]:
        idx = self.index.stats()
        return {
            "index": idx,
            "ledger": self.ledger.to_dict(),
            "clock": self.clock.to_dict(),
            "faults": self.faults.stats(),
            "avg_latency_ms": round(
                1000 * self.ledger.latency_s / max(1, self.ledger.searches + self.ledger.fetches), 2
            ),
        }

    def reset_ledger(self) -> None:
        self.ledger.searches = 0
        self.ledger.fetches = 0
        self.ledger.cost_usd = 0.0
        self.ledger.latency_s = 0.0
        self.ledger.failures = 0
        self.ledger.cache_hits = 0
        self.ledger._cache.clear()
