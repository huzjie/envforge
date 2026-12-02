"""预算：工具调用数 / token / 时长三重闸门。

为什么三重：只限调用数会让模型用超长 fetch 撑爆上下文；
只限 token 会让模型疯狂发短查询刷次数。三个一起才逼近真实成本。
"""
from __future__ import annotations

from dataclasses import dataclass

from ..errors import BudgetExceeded


@dataclass
class Budget:
    max_tool_calls: int = 150
    max_tokens: int = 128000
    max_seconds: float = 600.0

    def __post_init__(self) -> None:
        self.tool_calls = 0
        self.tokens = 0
        self.seconds = 0.0

    def spend_call(self, latency_s: float = 0.0) -> None:
        self.tool_calls += 1
        self.seconds += max(0.0, latency_s)
        if self.tool_calls > self.max_tool_calls:
            raise BudgetExceeded(f"tool_calls {self.tool_calls} > {self.max_tool_calls}")
        if self.seconds > self.max_seconds:
            raise BudgetExceeded(f"seconds {self.seconds:.1f} > {self.max_seconds}")

    def spend_tokens(self, n: int) -> None:
        self.tokens += max(0, n)
        if self.tokens > self.max_tokens:
            raise BudgetExceeded(f"tokens {self.tokens} > {self.max_tokens}")

    def remaining(self) -> dict:
        return {
            "tool_calls": self.max_tool_calls - self.tool_calls,
            "tokens": self.max_tokens - self.tokens,
            "seconds": round(self.max_seconds - self.seconds, 2),
        }

    def exhausted(self) -> bool:
        return (self.tool_calls >= self.max_tool_calls
                or self.tokens >= self.max_tokens
                or self.seconds >= self.max_seconds)

    def to_dict(self) -> dict:
        return {
            "max_tool_calls": self.max_tool_calls,
            "max_tokens": self.max_tokens,
            "max_seconds": self.max_seconds,
            "used_tool_calls": self.tool_calls,
            "used_tokens": self.tokens,
            "used_seconds": round(self.seconds, 2),
        }
