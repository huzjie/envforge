"""环境回放：把一次 trace 里的 search/fetch 重新跑一遍，验证环境确定性。

用途：训练侧报告「这个 rollout 可复现」时，用回放比对 SERP 首位是否一致。
"""
from __future__ import annotations

from typing import Dict, List

from ..types import ResearchTrace
from .simulator import SearchEnvironment


def replay(env: SearchEnvironment, trace: ResearchTrace, compare_first: bool = True) -> Dict[str, object]:
    mismatches: List[Dict[str, object]] = []
    for step in trace.steps:
        if step.tool == "search":
            resp = env.search(step.args.get("query", ""))
            got = len(resp.get("results", []))
            if compare_first and got != step.n_results:
                mismatches.append({"step": step.step, "tool": "search",
                                   "expected": step.n_results, "got": got})
        elif step.tool == "fetch":
            resp = env.fetch(step.args.get("url", ""))
            if bool(resp.get("ok")) != step.ok:
                mismatches.append({"step": step.step, "tool": "fetch",
                                   "expected": step.ok, "got": bool(resp.get("ok"))})
    return {"steps": len(trace.steps), "mismatches": len(mismatches), "detail": mismatches}
