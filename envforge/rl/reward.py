"""奖励函数：覆盖率为主，引用与效率为辅，未收敛扣分。

为什么这样配：
  覆盖率（coverage）是唯一真正衡量「答对没有」的信号，权重给 1.0；
  引用正确率只给 0.2 —— 它会诱导模型「多引用」而不是「答对」；
  效率 0.05 只用来打破平局，避免模型为了 +0.001 少搜一次而漏证据；
  步数惩罚按次计，是对「无限搜索」的唯一硬约束。
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence

from ..questions.rubric import score_answer
from ..types import ResearchQuestion, ResearchTrace, RewardBreakdown


@dataclass
class RewardConfig:
    coverage_weight: float = 1.0
    citation_weight: float = 0.2
    efficiency_weight: float = 0.05
    step_penalty: float = 0.002
    unfinished_penalty: float = 0.3
    max_tool_calls: int = 150
    correct_citation_bonus: float = 0.0


def compute_reward(trace: ResearchTrace, question: ResearchQuestion,
                   cfg: Optional[RewardConfig] = None) -> RewardBreakdown:
    cfg = cfg or RewardConfig()
    sc = score_answer(trace.answer, question.rubric)
    bd = RewardBreakdown(coverage=round(sc.coverage, 6))

    gold = set(question.gold_urls)
    if trace.citations:
        hit = len(gold & set(trace.citations))
        bd.citation = round(hit / max(1, len(trace.citations)), 6)
        # 引用了不存在的 URL 视为捏造，直接记一条 note
        fake = [c for c in trace.citations if c not in gold and not c.startswith("http")]
        if fake:
            bd.notes.append("non_url_citation")
    else:
        bd.citation = 0.0
        if sc.coverage > 0:
            bd.notes.append("uncited")

    calls = trace.tool_calls
    bd.efficiency = round(max(0.0, 1.0 - calls / max(1, cfg.max_tool_calls)), 6)

    penalty = cfg.step_penalty * calls
    if not trace.finished:
        penalty += cfg.unfinished_penalty
        bd.notes.append("unfinished")
    bd.penalty = round(penalty, 6)

    w_sum = (cfg.coverage_weight + cfg.citation_weight
             + cfg.efficiency_weight + cfg.correct_citation_bonus) or 1.0
    total = (cfg.coverage_weight * bd.coverage
             + cfg.citation_weight * bd.citation
             + cfg.efficiency_weight * bd.efficiency
             + cfg.correct_citation_bonus * bd.citation) / w_sum
    # 归一化到 [0,1]：权重怎么调都不会让奖励尺度漂移，组内比较才稳定
    bd.total = round(max(0.0, min(1.0, total - bd.penalty)), 6)
    return bd


def reward_batch(rows: Sequence[tuple[ResearchTrace, ResearchQuestion]],
                 cfg: Optional[RewardConfig] = None) -> List[RewardBreakdown]:
    return [compute_reward(t, q, cfg) for t, q in rows]
