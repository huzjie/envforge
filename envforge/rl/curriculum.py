"""课程学习：按难度分阶段解锁，避免一上来全是最难题导致奖励全 0。

难度分位切三段（easy/medium/hard），每阶段跑完 target_reward 才解锁下一段。
这是长时程 RL 最廉价也最有效的稳定器 —— 不需要改模型，只改采样分布。
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Sequence

from ..types import ResearchQuestion


@dataclass
class Stage:
    name: str
    lo: float
    hi: float
    target_reward: float
    unlocked: bool = False

    def to_dict(self) -> Dict[str, object]:
        return {"name": self.name, "lo": self.lo, "hi": self.hi,
                "target_reward": self.target_reward, "unlocked": self.unlocked}


class Curriculum:
    def __init__(self, stages: Sequence[Stage] | None = None) -> None:
        self.stages: List[Stage] = list(stages or [
            Stage("easy", 0.0, 0.3, 0.55, unlocked=True),
            Stage("medium", 0.3, 0.6, 0.45, unlocked=False),
            Stage("hard", 0.6, 1.01, 0.35, unlocked=False),
        ])
        self.progress: Dict[str, List[float]] = {s.name: [] for s in self.stages}
        self._cursor: Dict[str, int] = {}

    def stage_of(self, q: ResearchQuestion) -> Stage:
        for s in self.stages:
            if s.lo <= q.difficulty < s.hi:
                return s
        return self.stages[-1]

    def available(self, questions: Sequence[ResearchQuestion]) -> List[ResearchQuestion]:
        unlocked = {s.name for s in self.stages if s.unlocked}
        return [q for q in questions if self.stage_of(q).name in unlocked]

    def next_batch(self, questions: Sequence[ResearchQuestion], batch: int = 8) -> List[ResearchQuestion]:
        """从「最高已解锁阶段」取题并轮转。

        为什么不是从头取：一直取最简单的题会让高阶段永远攒不满样本，
        课程卡在第一段原地不动 —— 这是课程学习最常见的设计 bug。
        """
        unlocked = [s for s in self.stages if s.unlocked]
        stage = unlocked[-1] if unlocked else self.stages[0]
        pool = [q for q in questions if self.stage_of(q).name == stage.name]
        if not pool:
            pool = self.available(questions) or list(questions)
        pool = sorted(pool, key=lambda q: (q.difficulty, q.question_id))
        start = self._cursor.get(stage.name, 0) % max(1, len(pool))
        out = (pool[start:] + pool[:start])[:batch]
        self._cursor[stage.name] = start + len(out)
        return out

    def record(self, q: ResearchQuestion, reward: float) -> None:
        self.progress.setdefault(self.stage_of(q).name, []).append(float(reward))

    def maybe_advance(self) -> str:
        """检查当前已解锁的最高阶段是否达标，达标则解锁下一段。"""
        for i, s in enumerate(self.stages):
            if not s.unlocked or i + 1 >= len(self.stages):
                continue
            if self.stages[i + 1].unlocked:
                continue          # 下一段已解锁，继续看这一段之后的进度
            vals = self.progress.get(s.name, [])
            if len(vals) >= 4 and sum(vals) / len(vals) >= s.target_reward:
                self.stages[i + 1].unlocked = True
                return f"unlocked:{self.stages[i + 1].name}"
        return ""

    def to_dict(self) -> Dict[str, object]:
        return {
            "stages": [s.to_dict() for s in self.stages],
            "progress": {k: [round(x, 3) for x in v] for k, v in self.progress.items()},
        }
