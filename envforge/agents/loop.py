"""研究循环：把策略、工具箱、预算、轨迹串起来。

循环本身刻意保持「笨」：不做任何隐式的重试或纠错，一切策略行为都留给 Policy。
这样换模型时，行为差异能被完整归因到策略而不是 harness。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from ..errors import BudgetExceeded
from ..types import ResearchQuestion, ResearchTrace, ToolCall
from ..web.simulator import SearchEnvironment
from .budget import Budget
from .policy import Policy
from .protocol import estimate_tokens, format_observation
from .tools import Toolbox


@dataclass
class HarnessConfig:
    max_tool_calls: int = 150
    max_tokens: int = 128000
    max_seconds: float = 600.0
    max_steps: int = 24
    observation_chars: int = 1400
    verify_citation: bool = False


class ResearchAgent:
    def __init__(self, policy: Policy, env: SearchEnvironment,
                 cfg: Optional[HarnessConfig] = None, toolbox: Optional[Toolbox] = None) -> None:
        self.policy = policy
        self.env = env
        self.cfg = cfg or HarnessConfig()
        self.toolbox = toolbox or Toolbox(env)

    def run(self, q: ResearchQuestion) -> ResearchTrace:
        cfg = self.cfg
        budget = Budget(cfg.max_tool_calls, cfg.max_tokens, cfg.max_seconds)
        trace = ResearchTrace(question_id=q.question_id)
        self.policy.reset(q.question)
        self.toolbox.reset()
        context_chars = len(q.question)

        state: Dict[str, Any] = {"step": 0, "last": {}, "last_tool": "", "question": q.question}
        for step in range(cfg.max_steps):
            if budget.exhausted():
                trace.reason = "budget_exhausted"
                break
            action = self.policy.decide(state)
            tool = str(action.get("tool", "")).strip()
            args = action.get("args") or {}

            if tool == "finish":
                trace.answer = str(args.get("answer", ""))
                cites = args.get("citations") or []
                trace.citations = [str(c) for c in cites]
                trace.finished = True
                trace.reason = "finished"
                budget.spend_tokens(estimate_tokens(trace.answer))
                break

            if tool not in ("search", "fetch"):
                # 非法动作按「空检索」记一次，让策略的违规成本可见
                trace.steps.append(ToolCall(step=step + 1, tool="invalid",
                                            args=args, ok=False, detail=tool))
                state.update({"step": step + 1, "last": {}, "last_tool": "invalid"})
                continue

            try:
                budget.spend_call(self.env.cfg.search_latency_s if tool == "search" else 0.0)
            except BudgetExceeded:
                trace.reason = "budget_exhausted"
                break

            payload = self.toolbox.dispatch(tool, args)
            obs = format_observation(tool, payload, cfg.observation_chars)
            context_chars += len(obs)
            budget.spend_tokens(estimate_tokens(obs))
            state.update({"step": step + 1, "last": payload, "last_tool": tool})

        if not trace.finished and not trace.reason:
            trace.reason = "max_steps"
        trace.steps = list(self.toolbox.calls)
        trace.tokens = budget.tokens
        trace.wall_s = round(self.env.ledger.latency_s, 3)
        return trace
