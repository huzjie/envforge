"""分组 rollout：同一问题采样 group_size 次，得到可比的优势信号。"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Sequence

from ..agents.loop import HarnessConfig, ResearchAgent
from ..agents.policy import Policy
from ..types import ResearchQuestion, ResearchTrace
from ..web.simulator import SearchEnvironment
from .advantage import grpo_advantage
from .reward import RewardConfig, compute_reward


@dataclass
class RolloutRow:
    question_id: str
    rewards: List[float] = field(default_factory=list)
    advantages: List[float] = field(default_factory=list)
    traces: List[ResearchTrace] = field(default_factory=list)
    coverage: List[float] = field(default_factory=list)

    def to_dict(self) -> Dict[str, object]:
        return {
            "question_id": self.question_id,
            "mean_reward": round(sum(self.rewards) / max(1, len(self.rewards)), 6),
            "rewards": [round(r, 4) for r in self.rewards],
            "advantages": [round(a, 4) for a in self.advantages],
            "mean_coverage": round(sum(self.coverage) / max(1, len(self.coverage)), 6),
            "tool_calls": [t.tool_calls for t in self.traces],
        }


def rollout_group(question: ResearchQuestion, policy_factory: Callable[[int], Policy],
                  env: SearchEnvironment, group_size: int = 8,
                  harness: Optional[HarnessConfig] = None,
                  reward_cfg: Optional[RewardConfig] = None) -> RolloutRow:
    row = RolloutRow(question_id=question.question_id)
    for i in range(group_size):
        policy = policy_factory(i)
        env.reset_ledger()
        trace = ResearchAgent(policy, env, harness).run(question)
        bd = compute_reward(trace, question, reward_cfg)
        row.rewards.append(bd.total)
        row.coverage.append(bd.coverage)
        row.traces.append(trace)
    row.advantages = grpo_advantage(row.rewards)
    return row


def rollout_many(questions: Sequence[ResearchQuestion], policy_factory: Callable[[int], Policy],
                 env: SearchEnvironment, group_size: int = 8,
                 harness: Optional[HarnessConfig] = None,
                 reward_cfg: Optional[RewardConfig] = None) -> List[RolloutRow]:
    return [rollout_group(q, policy_factory, env, group_size, harness, reward_cfg)
            for q in questions]


def summarize_rollouts(rows: Sequence[RolloutRow]) -> Dict[str, object]:
    n = sum(len(r.rewards) for r in rows) or 1
    all_rewards = [x for r in rows for x in r.rewards]
    all_cov = [x for r in rows for x in r.coverage]
    zero_var = sum(1 for r in rows if max(r.rewards) - min(r.rewards) < 1e-9)
    return {
        "groups": len(rows),
        "samples": n,
        "mean_reward": round(sum(all_rewards) / n, 4),
        "mean_coverage": round(sum(all_cov) / n, 4),
        "zero_variance_groups": zero_var,
        "zero_variance_rate": round(zero_var / max(1, len(rows)), 4),
        "mean_abs_advantage": round(sum(abs(a) for r in rows for a in r.advantages) / n, 4),
    }
