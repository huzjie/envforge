import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""故障注入：限流 / 超时 / 付费墙，以及确定性复现。"""
from envforge.web.faults import FaultConfig, FaultInjector

inj = FaultInjector(FaultConfig(p_rate_limit=0.1, p_timeout=0.1, p_paywall=0.1, seed=7))
for i in range(30):
    inj.check("search", f"query-{i}")

print("故障统计:", inj.stats())
print()

a = FaultInjector(FaultConfig(p_timeout=0.2, seed=11))
b = FaultInjector(FaultConfig(p_timeout=0.2, seed=11))
seq_a = [a.check("search", f"q{i}") for i in range(10)]
seq_b = [b.check("search", f"q{i}") for i in range(10)]
print("同 seed 序列一致:", seq_a == seq_b)
print("序列样例:", seq_a)
