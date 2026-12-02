"""评测套件：一次跑「检索质量 + 智能体表现 + 成本」三块。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence

from ..agents.budget import Budget
from ..agents.loop import HarnessConfig, ResearchAgent
from ..agents.policy import Policy
from ..index.inverted import BM25Index
from ..questions.rubric import score_answer
from ..types import ResearchQuestion, ResearchTrace
from ..web.simulator import SearchEnvironment
from .metrics import ci95, mean, mrr, pass_at_k, percentile, recall_at_k, stdev


@dataclass
class EvalConfig:
    group_size: int = 4
    pass_k: int = 1
    retrieval_k: int = 10
    max_steps: int = 24
    max_tool_calls: int = 150
    success_coverage: float = 0.75


@dataclass
class EvalResult:
    rows: List[Dict[str, object]] = field(default_factory=list)
    summary: Dict[str, object] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, object]:
        return {"rows": self.rows, "summary": self.summary}


def retrieval_eval(questions: Sequence[ResearchQuestion], index: BM25Index,
                   k: int = 10, as_of: Optional[str] = None) -> Dict[str, float]:
    r5, r10, rr = [], [], []
    for q in questions:
        hits = index.search(q.question, top_k=k, as_of=as_of or q.as_of)
        ranked = [h.chunk.doc_id for h in hits]
        r5.append(recall_at_k(ranked, q.gold_doc_ids, 5))
        r10.append(recall_at_k(ranked, q.gold_doc_ids, 10))
        rr.append(mrr(ranked, q.gold_doc_ids))
    return {
        "recall@5": round(mean(r5), 4),
        "recall@10": round(mean(r10), 4),
        "mrr": round(mean(rr), 4),
    }


def run_suite(env: SearchEnvironment, questions: Sequence[ResearchQuestion],
              policy_factory, cfg: Optional[EvalConfig] = None) -> EvalResult:
    cfg = cfg or EvalConfig()
    harness = HarnessConfig(max_tool_calls=cfg.max_tool_calls, max_steps=cfg.max_steps)
    rows: List[Dict[str, object]] = []
    covers: List[float] = []
    steps: List[float] = []
    costs: List[float] = []

    for q in questions:
        group_cover: List[float] = []
        group_steps: List[int] = []
        group_reward: List[float] = []
        group_cost: List[float] = []
        for i in range(cfg.group_size):
            env.reset_ledger()
            trace: ResearchTrace = ResearchAgent(policy_factory(i), env, harness).run(q)
            sc = score_answer(trace.answer, q.rubric)
            group_cover.append(sc.coverage)
            group_steps.append(trace.tool_calls)
            group_cost.append(env.ledger.cost_usd)
            group_reward.append(sc.coverage)
        c = sum(1 for x in group_cover if x >= cfg.success_coverage)
        covers.append(max(group_cover))
        steps.append(mean(group_steps))
        costs.append(mean(group_cost))
        rows.append({
            "question_id": q.question_id,
            "hops": q.hops,
            "difficulty": q.difficulty,
            "coverage_max": round(max(group_cover), 4),
            "coverage_mean": round(mean(group_cover), 4),
            "tool_calls_mean": round(mean(group_steps), 2),
            "cost_usd": round(mean(group_cost), 8),
            "pass_at_k": round(pass_at_k(cfg.group_size, c, cfg.pass_k), 4),
            "retrieval_hits": retrieval_eval([q], env.index, cfg.retrieval_k),
        })

    summary = {
        "n_questions": len(questions),
        "group_size": cfg.group_size,
        "pass_at_k": round(mean([r["pass_at_k"] for r in rows]), 4) if rows else 0.0,
        "coverage_mean": round(mean(covers), 4),
        "coverage_ci95": ci95(covers),
        "coverage_stdev": round(stdev(covers), 4),
        "coverage_p50": round(percentile(covers, 50), 4),
        "tool_calls_mean": round(mean(steps), 2),
        "tool_calls_max": max(steps) if steps else 0,
        "cost_usd_total": round(sum(costs), 8),
        "cost_usd_per_task": round(mean(costs), 8) if costs else 0.0,
        "retrieval": retrieval_eval(questions, env.index, cfg.retrieval_k),
        "env": env.stats(),
    }
    return EvalResult(rows=rows, summary=summary)
