"""经验缓冲：按题去重、保留最近 N 组，支持按难度分层采样。"""
from __future__ import annotations

from collections import deque
from typing import Deque, Dict, List, Optional


class ExperienceBuffer:
    def __init__(self, capacity: int = 512) -> None:
        self.capacity = capacity
        self._rows: Deque[Dict] = deque(maxlen=capacity)
        self._seen: Dict[str, int] = {}

    def add(self, row: Dict) -> bool:
        qid = row.get("question_id", "")
        if qid in self._seen:
            # 覆盖旧的一条：把旧的删掉再放新的（同等容量下保留最新）
            self._rows = deque((r for r in self._rows if r.get("question_id") != qid),
                               maxlen=self.capacity)
        self._rows.append(row)
        self._seen[qid] = self._seen.get(qid, 0) + 1
        return True

    def extend(self, rows: List[Dict]) -> int:
        n = 0
        for r in rows:
            self.add(r)
            n += 1
        return n

    def sample(self, k: int, difficulty: float | None = None, tol: float = 0.2) -> List[Dict]:
        pool = list(self._rows)
        if difficulty is not None:
            filt = [r for r in pool if abs(r.get("difficulty", 0.0) - difficulty) <= tol]
            pool = filt or pool
        return pool[-k:]

    def stats(self) -> Dict[str, object]:
        rewards = [r.get("mean_reward", 0.0) for r in self._rows]
        return {
            "size": len(self._rows),
            "capacity": self.capacity,
            "mean_reward": round(sum(rewards) / len(rewards), 4) if rewards else 0.0,
            "unique_questions": len({r.get("question_id") for r in self._rows}),
        }

    def clear(self) -> None:
        self._rows.clear()
        self._seen.clear()
