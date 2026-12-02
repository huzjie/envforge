"""端到端装配：配置 → 语料 → 索引 → 环境 → 问题集。

把「怎么把零件拼起来」收到一处，CLI 与脚本只调用它，避免各处重复装配逻辑。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .config import dig
from .corpus.pipeline import CorpusStats, build_corpus
from .index.inverted import BM25Index
from .questions.generator import GenConfig, QuestionGenerator
from .types import Chunk, ResearchQuestion
from .web.clock import SimClock
from .web.faults import FaultConfig, FaultInjector
from .web.simulator import EnvConfig, SearchEnvironment


@dataclass
class Built:
    chunks: List[Chunk] = field(default_factory=list)
    index: Optional[BM25Index] = None
    env: Optional[SearchEnvironment] = None
    questions: List[ResearchQuestion] = field(default_factory=list)
    corpus_stats: Optional[CorpusStats] = None
    gen_stats: Dict[str, Any] = field(default_factory=dict)


def build_index(cfg: Dict[str, Any]) -> tuple[List[Chunk], BM25Index, CorpusStats]:
    c = cfg.get("corpus", {})
    chunks, stats = build_corpus(
        c.get("dir", "data/corpus"),
        min_chars=int(c.get("min_chars", 80)),
        max_chars=int(c.get("max_chars", 1200)),
        overlap=int(c.get("overlap", 80)),
        dedupe_threshold=int(c.get("dedupe_threshold", 3)),
    )
    ic = cfg.get("index", {})
    index = BM25Index(k1=float(ic.get("k1", 1.2)), b=float(ic.get("b", 0.75)))
    index.add_many(chunks)
    return chunks, index, stats


def build_env(cfg: Dict[str, Any], chunks: List[Chunk], index: BM25Index) -> SearchEnvironment:
    w = cfg.get("web", {})
    cost = cfg.get("cost", {})
    env_cfg = EnvConfig(
        top_k=int(w.get("top_k", 10)),
        snippet_width=int(w.get("snippet_width", 240)),
        distractors=int(w.get("distractors", 3)),
        search_latency_s=float(cost.get("sim_search_latency_s", 0.8)),
        search_cost_usd=float(cost.get("sim_search_usd", 0.000002)),
        seed=int(w.get("seed", 7)),
    )
    rate = float(w.get("fault_rate", 0.0))
    faults = FaultInjector(FaultConfig(
        p_rate_limit=rate / 3, p_timeout=rate / 3, p_paywall=rate / 3,
        p_notfound=rate / 6, seed=int(w.get("seed", 7)),
    ))
    clock = SimClock(current=str(w.get("as_of", "2026-12-01")))
    return SearchEnvironment(chunks, index=index, clock=clock, faults=faults, cfg=env_cfg)


def build_questions(cfg: Dict[str, Any], index: BM25Index) -> tuple[List[ResearchQuestion], Dict[str, Any]]:
    q = cfg.get("questions", {})
    gen = QuestionGenerator(index, GenConfig(
        n=int(q.get("n", 20)),
        max_hops=int(q.get("max_hops", 3)),
        as_of=str(q.get("as_of", "2026-12-01")),
        seed=int(q.get("seed", 11)),
    ))
    qs = gen.generate()
    return qs, gen.stats.to_dict()


def build_all(cfg: Dict[str, Any], with_questions: bool = True) -> Built:
    chunks, index, stats = build_index(cfg)
    env = build_env(cfg, chunks, index)
    built = Built(chunks=chunks, index=index, env=env, corpus_stats=stats)
    if with_questions:
        built.questions, built.gen_stats = build_questions(cfg, index)
    return built
