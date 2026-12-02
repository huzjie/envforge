"""轨迹摘要与统计。"""
from __future__ import annotations

from collections import Counter
from typing import Dict, List

from ..types import ResearchTrace


def summarize_trace(t: ResearchTrace) -> Dict[str, object]:
    tools = Counter(s.tool for s in t.steps)
    return {
        "question_id": t.question_id,
        "finished": t.finished,
        "reason": t.reason,
        "tool_calls": t.tool_calls,
        "searches": tools.get("search", 0),
        "fetches": tools.get("fetch", 0),
        "invalid": tools.get("invalid", 0),
        "tokens": t.tokens,
        "wall_s": t.wall_s,
        "n_citations": len(t.citations),
        "answer_chars": len(t.answer),
    }


def aggregate_traces(traces: List[ResearchTrace]) -> Dict[str, object]:
    n = len(traces) or 1
    sums = [summarize_trace(t) for t in traces]
    return {
        "n": len(traces),
        "finish_rate": round(sum(1 for t in traces if t.finished) / n, 4),
        "mean_tool_calls": round(sum(s["tool_calls"] for s in sums) / n, 2),
        "mean_searches": round(sum(s["searches"] for s in sums) / n, 2),
        "mean_fetches": round(sum(s["fetches"] for s in sums) / n, 2),
        "mean_tokens": round(sum(s["tokens"] for s in sums) / n, 1),
        "mean_wall_s": round(sum(s["wall_s"] for s in sums) / n, 2),
        "total_tool_calls": sum(s["tool_calls"] for s in sums),
    }


def failure_attribution(traces: List[ResearchTrace]) -> Dict[str, int]:
    """失败归因：预算耗尽 / 步数上限 / 未收敛。"""
    out: Dict[str, int] = {}
    for t in traces:
        if t.finished:
            continue
        out[t.reason or "unknown"] = out.get(t.reason or "unknown", 0) + 1
    return out
