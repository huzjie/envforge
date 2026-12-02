import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""模拟-真实差距：干净环境 vs 脏环境。"""
from envforge.agents import MockCompetencePolicy
from envforge.config import load_config
from envforge.eval.sim2real import compare_envs, make_perturbed_env
from envforge.eval.suite import EvalConfig
from envforge.pipeline import build_all

cfg = load_config()
built = build_all(cfg)
dirty = make_perturbed_env(built.chunks, built.index, fault_rate=0.12, distractors=8)

r = compare_envs(built.env, dirty, built.questions[:6],
                 lambda i: MockCompetencePolicy(0.9, seed=i),
                 EvalConfig(group_size=2, max_steps=12))
print("干净环境 coverage:", r["clean"]["coverage_mean"])
print("脏环境   coverage:", r["dirty"]["coverage_mean"])
print("掉分:", r["gap_coverage"], f"({r['relative_drop']*100:.1f}%)")
print("多花的工具调用:", r["gap_tool_calls"])
