"""把 EvalResult 渲染成 Markdown 报告。"""
from __future__ import annotations

from typing import Dict, List

from ..utils.table import render_table


def render_markdown(result: Dict[str, object], title: str = "envforge 评测报告") -> str:
    s: Dict[str, object] = result.get("summary", {}) or {}
    rows: List[Dict[str, object]] = result.get("rows", []) or []

    lines = [f"# {title}", ""]
    lines.append(f"- 题目数：{s.get('n_questions')}")
    lines.append(f"- 每题采样：{s.get('group_size')}")
    lines.append(f"- pass@k：{s.get('pass_at_k')}")
    lines.append(f"- 覆盖率均值：{s.get('coverage_mean')}（95% CI {s.get('coverage_ci95')}）")
    lines.append(f"- 覆盖率中位数：{s.get('coverage_p50')}")
    lines.append(f"- 平均工具调用：{s.get('tool_calls_mean')}（最大 {s.get('tool_calls_max')}）")
    lines.append(f"- 单任务成本：{s.get('cost_usd_per_task')} USD")
    lines.append("")
    ret = s.get("retrieval", {}) or {}
    lines.append("## 检索质量")
    lines.append("")
    lines.append(f"- recall@5 = {ret.get('recall@5')}，recall@10 = {ret.get('recall@10')}，MRR = {ret.get('mrr')}")
    lines.append("")
    lines.append("## 逐题明细")
    lines.append("")
    table = [
        [r["question_id"], r["hops"], r["difficulty"], r["coverage_max"],
         r["tool_calls_mean"], r["pass_at_k"]]
        for r in rows
    ]
    lines.append(render_table(table, headers=["题目", "跳数", "难度", "最高覆盖", "调用数", "pass@k"],
                              aligns=["left", "center", "right", "right", "right", "right"]))
    lines.append("")
    env = s.get("env", {}) or {}
    led = env.get("ledger", {}) or {}
    lines.append("## 环境账本")
    lines.append("")
    lines.append(f"- 搜索 {led.get('searches')} 次，抓取 {led.get('fetches')} 次，"
                 f"失败 {led.get('failures')} 次，缓存命中 {led.get('cache_hits')} 次")
    lines.append(f"- 环境总成本 {led.get('cost_usd')} USD，总延迟 {led.get('latency_s')} s")
    return "\n".join(lines) + "\n"
