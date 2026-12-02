"""工具箱：把 SearchEnvironment 包成 tool 调用，并统一记账。"""
from __future__ import annotations

import time
from typing import Any, Dict, List

from ..types import ToolCall
from ..web.simulator import SearchEnvironment


class Toolbox:
    def __init__(self, env: SearchEnvironment, record_latency: bool = True) -> None:
        self.env = env
        self.record_latency = record_latency
        self.calls: List[ToolCall] = []
        self._step = 0

    def dispatch(self, tool: str, args: Dict[str, Any]) -> Dict[str, Any]:
        self._step += 1
        t0 = time.perf_counter()
        if tool == "search":
            payload = self.env.search(str(args.get("query", "")), top_k=args.get("top_k"))
            payload["n"] = len(payload.get("results", []))
        elif tool == "fetch":
            payload = self.env.fetch(str(args.get("url", "")))
            payload["n"] = len(payload.get("content", ""))
        else:
            raise ValueError(f"未知工具: {tool}")
        wall = time.perf_counter() - t0
        sim_lat = 0.0
        if self.record_latency:
            sim_lat = self.env.cfg.search_latency_s if tool == "search" else 0.0
        self.calls.append(ToolCall(
            step=self._step,
            tool=tool,
            args=dict(args),
            ok=bool(payload.get("ok")),
            latency_s=round(wall + sim_lat, 6),
            n_results=payload.get("n", 0),
            detail=str(payload.get("error", ""))[:120],
        ))
        return payload

    def reset(self) -> None:
        self.calls = []
        self._step = 0
