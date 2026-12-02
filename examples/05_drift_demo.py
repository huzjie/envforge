import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""内容漂移：同一 URL 在不同快照里内容会变。"""
from envforge.corpus import build_corpus
from envforge.web.clock import SimClock
from envforge.web.drift import DriftConfig, DriftEngine
from envforge.web.simulator import SearchEnvironment

chunks, _ = build_corpus("data/corpus")
env = SearchEnvironment(chunks, clock=SimClock("2026-11-01"))
drift = DriftEngine(DriftConfig(fraction=0.5, magnitude=0.3, seed=5))

before = env.search("沧澜数据二期")["results"]
url = before[0]["url"] if before else ""
old = env.fetch(url)["content"]

info = env.advance(90, drift=drift)
after = env.fetch(url)["content"]

print("推进:", info)
print("旧内容片段:", old[:90].replace("\n", " "))
print("新内容片段:", after[:90].replace("\n", " "))
diff_at = next((i for i, (a, b) in enumerate(zip(old, after)) if a != b), -1)
print("是否变化:", old != after, f"首个差异位置={diff_at}")
if diff_at >= 0:
    lo = max(0, diff_at - 12)
    print("  旧:", old[lo:diff_at + 18].replace(chr(10), " "))
    print("  新:", after[lo:diff_at + 18].replace(chr(10), " "))
print("漂移统计:", drift.stats())
