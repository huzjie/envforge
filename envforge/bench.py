"""基准：四项硬指标，全部可复算。

1. 检索：recall@5/@10、MRR（含/不含干扰项）
2. 成本：单次 rollout 与一次训练跑的「真实 vs 本地」
3. 奖励曲线：mock 策略 skill 扫描，验证奖励随能力单调
4. 模拟-真实差距：干净环境 vs 脏环境的覆盖率掉落
"""
from __future__ import annotations

import time
from typing import Any, Dict, List

from .agents.loop import HarnessConfig
from .agents.policy import MockCompetencePolicy
from .eval.metrics import mean
from .eval.sim2real import compare_envs, make_perturbed_env
from .eval.suite import EvalConfig, retrieval_eval, run_suite
from .observability.cost import CostModel
from .pipeline import build_all
from .config import dig
from .corpus.synth import distractor_chunks, expand_chunks
from .index.inverted import BM25Index


def _reward_curve(questions, env, skills: List[float], group: int = 3) -> List[Dict[str, float]]:
    out: List[Dict[str, float]] = []
    for s in skills:
        factory = (lambda sk: (lambda i: MockCompetencePolicy(skill=sk, seed=7 + i)))(s)
        res = run_suite(env, questions, factory, EvalConfig(group_size=group, max_steps=16))
        out.append({
            "skill": s,
            "coverage": res.summary["coverage_mean"],
            "tool_calls": res.summary["tool_calls_mean"],
            "pass_at_k": res.summary["pass_at_k"],
        })
    return out


def _scale_probe(built, factor: int = 40, n_distract: int = 400) -> Dict[str, Any]:
    """规模探针：把语料扩到千级 chunk，看索引构建与查询是否线性。"""
    out: Dict[str, Any] = {}
    cases = [
        ("origin", list(built.chunks)),
        (f"x{factor}", expand_chunks(built.chunks, factor=factor, seed=31)),
        (f"x{factor}+distract", expand_chunks(built.chunks, factor=factor, seed=31)
         + distractor_chunks(built.chunks, n=n_distract, seed=41)),
    ]
    for label, chunks in cases:
        t0 = time.perf_counter()
        idx = BM25Index().add_many(chunks)
        build_ms = (time.perf_counter() - t0) * 1000
        queries = [q.question for q in built.questions[:24]]
        t0 = time.perf_counter()
        for qq in queries:
            idx.search(qq, top_k=10)
        q_ms = (time.perf_counter() - t0) / max(1, len(queries)) * 1000
        if label == "origin":
            rec = retrieval_eval(built.questions, idx)
            rec["top1"] = _top1_rate(idx, built.questions)
        else:
            rec = {
                "recall@5": _recall_vs_origin(idx, built.questions, 5),
                "recall@10": _recall_vs_origin(idx, built.questions, 10),
                "top1": _top1_rate(idx, built.questions),
            }
        out[label] = {
            "chunks": idx.size,
            "vocab": idx.vocab_size,
            "build_ms": round(build_ms, 2),
            "query_ms": round(q_ms, 3),
            **{k: v for k, v in rec.items()},
        }
    return out


def _recall_vs_origin(idx: BM25Index, questions, k: int) -> float:
    """扩增语料里原文档仍在，用「原 doc_id 是否进 top-k」衡量抗干扰能力。"""
    vals = []
    for q in questions:
        hits = idx.search(q.question, top_k=k, as_of=q.as_of)
        got = {h.chunk.doc_id for h in hits}
        vals.append(1.0 if any(d in got for d in q.gold_doc_ids) else 0.0)
    return round(sum(vals) / len(vals), 4) if vals else 0.0


def _top1_rate(idx: BM25Index, questions) -> float:
    """gold 是否排在第一位 —— 比 recall@k 敏感得多，能暴露「同题材干扰」的伤害。"""
    hit = 0
    for q in questions:
        hits = idx.search(q.question, top_k=1, as_of=q.as_of)
        if hits and hits[0].chunk.doc_id in q.gold_doc_ids:
            hit += 1
    return round(hit / max(1, len(questions)), 4)


def run_bench(cfg: Dict[str, Any]) -> Dict[str, Any]:
    built = build_all(cfg)
    idx, env, qs = built.index, built.env, built.questions
    cm = CostModel(
        live_usd_per_search=float(dig(cfg, "cost.live_search_usd", 0.0005)),
        live_latency_s=float(dig(cfg, "cost.live_search_latency_s", 186.0)),
        sim_usd_per_search=float(dig(cfg, "cost.sim_search_usd", 0.000002)),
        sim_latency_s=float(dig(cfg, "cost.sim_search_latency_s", 0.8)),
    )

    ret = retrieval_eval(qs, idx, k=10)
    curve = _reward_curve(qs, env, [0.1, 0.3, 0.5, 0.7, 0.9, 1.0])
    dirty = make_perturbed_env(built.chunks, idx)
    s2r = compare_envs(env, dirty, qs, lambda i: MockCompetencePolicy(skill=0.9, seed=7 + i),
                       EvalConfig(group_size=2, max_steps=16))

    monotone = all(curve[i + 1]["coverage"] >= curve[i]["coverage"] - 0.06
                   for i in range(len(curve) - 1))
    return {
        "scale": _scale_probe(built),
        "corpus": built.corpus_stats.to_dict() if built.corpus_stats else {},
        "index": idx.stats(),
        "questions": len(qs),
        "retrieval": ret,
        "cost_rollout": cm.per_rollout(120),
        "cost_training": cm.training_run(),
        "reward_curve": curve,
        "reward_monotone": monotone,
        "sim2real": {
            "clean_coverage": s2r["clean"]["coverage_mean"],
            "dirty_coverage": s2r["dirty"]["coverage_mean"],
            "gap_coverage": s2r["gap_coverage"],
            "relative_drop": s2r["relative_drop"],
            "gap_tool_calls": s2r["gap_tool_calls"],
        },
    }
