"""评测侧：指标、套件、报告、模拟-真实差距。"""
from .metrics import mean, mrr, pass_at_k, recall_at_k, stdev
from .suite import EvalConfig, run_suite, retrieval_eval
from .report import render_markdown
from .sim2real import compare_envs, make_perturbed_env

__all__ = [
    "mean",
    "stdev",
    "pass_at_k",
    "recall_at_k",
    "mrr",
    "EvalConfig",
    "run_suite",
    "retrieval_eval",
    "render_markdown",
    "compare_envs",
    "make_perturbed_env",
]
