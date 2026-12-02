"""模拟-真实差距：把同一策略放到「更脏」的环境里再跑一遍。

真实网页比我们的模拟环境脏：有故障、有漂移、干扰更多、还有付费墙。
如果只在干净环境评测，收益会被高估。这个模块负责量化「脏化」带来的掉落。
"""
from __future__ import annotations

from typing import Dict, List, Optional, Sequence

from ..agents.loop import HarnessConfig
from ..index.inverted import BM25Index
from ..types import Chunk, ResearchQuestion
from ..web.drift import DriftConfig, DriftEngine
from ..web.faults import FaultConfig, FaultInjector
from ..web.simulator import EnvConfig, SearchEnvironment
from .metrics import mean
from .suite import EvalConfig, run_suite


def make_perturbed_env(chunks: Sequence[Chunk], index: Optional[BM25Index] = None,
                       fault_rate: float = 0.06, distractors: int = 6,
                       drift_fraction: float = 0.25, seed: int = 21) -> SearchEnvironment:
    """构造「脏环境」：故障 + 更多干扰 + 内容漂移。"""
    cfg = EnvConfig(distractors=distractors, seed=seed)
    faults = FaultInjector(FaultConfig(
        p_rate_limit=fault_rate / 3,
        p_timeout=fault_rate / 3,
        p_paywall=fault_rate / 3,
        p_notfound=fault_rate / 6,
        seed=seed,
    ))
    env = SearchEnvironment(list(chunks), index=index, faults=faults, cfg=cfg)
    drift = DriftEngine(DriftConfig(fraction=drift_fraction, seed=seed))
    env.advance(30, drift=drift)
    return env


def compare_envs(clean: SearchEnvironment, dirty: SearchEnvironment,
                 questions: Sequence[ResearchQuestion], policy_factory,
                 cfg: Optional[EvalConfig] = None) -> Dict[str, object]:
    a = run_suite(clean, questions, policy_factory, cfg)
    b = run_suite(dirty, questions, policy_factory, cfg)
    ca = a.summary["coverage_mean"]
    cb = b.summary["coverage_mean"]
    return {
        "clean": a.summary,
        "dirty": b.summary,
        "gap_coverage": round(ca - cb, 4),
        "relative_drop": round((ca - cb) / ca, 4) if ca else 0.0,
        "gap_tool_calls": round(b.summary["tool_calls_mean"] - a.summary["tool_calls_mean"], 2),
        "clean_rows": a.rows,
        "dirty_rows": b.rows,
    }
