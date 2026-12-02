import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
"""评测套件：检索质量 + 智能体表现 + 成本，一次跑完。"""
from envforge.agents import HeuristicPolicy
from envforge.config import load_config
from envforge.eval.report import render_markdown
from envforge.eval.suite import EvalConfig, run_suite
from envforge.pipeline import build_all

cfg = load_config()
built = build_all(cfg)
res = run_suite(built.env, built.questions[:6], lambda i: HeuristicPolicy(),
                EvalConfig(group_size=2, max_steps=12))
s = res.summary

print("pass@1 =", s["pass_at_k"])
print("coverage =", s["coverage_mean"], "CI", s["coverage_ci95"])
print("tool_calls =", s["tool_calls_mean"])
print("cost/task =", s["cost_usd_per_task"])
print("retrieval =", s["retrieval"])
print()
print(render_markdown(res.to_dict())[:800])
