"""命令行入口。

子命令：
    doctor         环境自检（10 项）
    build-index    构建语料 + 索引 + 快照
    gen-questions  生成带 rubric 的问题集
    run            跑单题，打印完整轨迹
    eval           跑评测套件并输出 Markdown 报告
    bench          跑基准（检索 / 成本 / 奖励曲线 / 模拟-真实差距）
    serve          起 HTTP 服务
    version        打印版本
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from . import __version__
from .agents.loop import HarnessConfig, ResearchAgent
from .agents.policy import HeuristicPolicy, MockCompetencePolicy
from .config import dig, dump_config, load_config
from .eval.report import render_markdown
from .eval.suite import EvalConfig, run_suite
from .index.store import IndexStore
from .logging import get_logger, set_level
from .observability.cost import CostModel
from .pipeline import build_all, build_env, build_index, build_questions
from .questions.rubric import score_answer
from .questions.verifier import verify_batch
from .rl.rollout import rollout_many, summarize_rollouts
from .utils.jsonl import write_jsonl
from .utils.table import render_table
from .web.simulator import SearchEnvironment

log = get_logger("cli")


def _policy_factory(cfg: Dict[str, Any]):
    a = cfg.get("agent", {})
    strategy = str(a.get("strategy", "plan_then_search"))
    skill = float(a.get("skill", 0.7))
    if strategy == "mock":
        return lambda i: MockCompetencePolicy(skill=skill, seed=7 + i)
    return lambda i: HeuristicPolicy(strategy=strategy, seed=7 + i)


# --------------------------------------------------------------------------- #
def cmd_doctor(cfg: Dict[str, Any]) -> int:
    checks: List[tuple[str, bool, str]] = []

    def add(name: str, ok: bool, detail: str = "") -> None:
        checks.append((name, ok, detail))

    # 1 配置
    try:
        add("配置可解析", True, f"corpus.dir={dig(cfg, 'corpus.dir')}")
    except Exception as exc:  # noqa: BLE001
        add("配置可解析", False, str(exc))

    # 2 语料
    try:
        chunks, index, stats = build_index(cfg)
        add("语料可装载", len(chunks) > 0, f"{stats.n_docs} docs / {stats.n_chunks} chunks")
    except Exception as exc:  # noqa: BLE001
        add("语料可装载", False, str(exc))
        return _report(checks)

    # 3 索引
    hits = index.search("加速卡 功耗", top_k=3)
    add("BM25 检索可用", len(hits) > 0, f"top1={hits[0].chunk.title[:16] if hits else '-'}")

    # 4 时点过滤
    fut = index.search("沧澜数据二期", top_k=5, as_of="2026-09-01")
    leaked = [h.chunk for h in fut if h.chunk.published > "2026-09-01"]
    add("时点过滤无泄漏", not leaked, f"as_of=2026-09-01 命中 {len(fut)} 条")

    # 5 环境
    env = build_env(cfg, chunks, index)
    resp = env.search("XQ-900 单卡功耗")
    add("模拟 SERP 可用", bool(resp.get("ok")) and len(resp.get("results", [])) > 0,
        f"{len(resp.get('results', []))} 条结果")

    # 6 抓取
    url = resp["results"][0]["url"] if resp.get("results") else ""
    body = env.fetch(url) if url else {"ok": False}
    add("抓取可用", bool(body.get("ok")), f"{len(body.get('content', ''))} 字符")

    # 7 问题合成
    qs, gstats = build_questions(cfg, index)
    add("问题合成可用", len(qs) > 0, f"{len(qs)} 题 / 跳数 {gstats.get('hops_hist')}")

    # 8 rubric 判分
    if qs:
        sc = score_answer("；".join(k for it in qs[0].rubric.items for k in it.keywords), qs[0].rubric)
        add("rubric 判分可用", sc.coverage == 1.0, f"满分自测 coverage={sc.coverage}")
    else:
        add("rubric 判分可用", False, "无题可测")

    # 9 校验闸门
    vr = verify_batch(qs, index)
    add("问题校验通过", vr["pass_rate"] >= 0.9, f"pass_rate={vr['pass_rate']}")

    # 10 智能体
    if qs:
        env.reset_ledger()
        tr = ResearchAgent(_policy_factory(cfg)(0), env).run(qs[0])
        add("智能体可跑", tr.finished and len(tr.answer) > 0,
            f"{tr.tool_calls} 次调用 / {len(tr.answer)} 字符答案")
    else:
        add("智能体可跑", False, "无题可跑")

    return _report(checks)


def _report(checks: List[tuple[str, bool, str]]) -> int:
    rows = [[("PASS" if ok else "FAIL"), name, detail] for name, ok, detail in checks]
    print(render_table(rows, headers=["状态", "检查项", "详情"], aligns=["center", "left", "left"]))
    ok_n = sum(1 for _, ok, _ in checks if ok)
    print(f"\n{ok_n}/{len(checks)} 项通过")
    return 0 if ok_n == len(checks) else 1


# --------------------------------------------------------------------------- #
def cmd_build_index(cfg: Dict[str, Any], out: str) -> int:
    chunks, index, stats = build_index(cfg)
    store = IndexStore(out)
    store.save(chunks, "default", extra={"stats": stats.to_dict()})
    print(json.dumps({"index": index.stats(), "corpus": stats.to_dict(),
                      "store": str(store.root)}, ensure_ascii=False, indent=2))
    return 0


def cmd_gen_questions(cfg: Dict[str, Any], out: str) -> int:
    chunks, index, _ = build_index(cfg)
    qs, gstats = build_questions(cfg, index)
    n = write_jsonl(out, (q.to_dict() for q in qs))
    vr = verify_batch(qs, index)
    print(json.dumps({"written": n, "path": out, "gen": gstats,
                      "verify": {"pass_rate": vr["pass_rate"], "n": vr["n"]}},
                     ensure_ascii=False, indent=2))
    return 0


def cmd_run(cfg: Dict[str, Any], qid: str) -> int:
    built = build_all(cfg)
    q = next((x for x in built.questions if x.question_id == qid), None)
    if q is None:
        q = built.questions[0]
    env = built.env
    env.reset_ledger()
    tr = ResearchAgent(_policy_factory(cfg)(0), env).run(q)
    sc = score_answer(tr.answer, q.rubric)
    print(f"Q [{q.question_id}] hops={q.hops} diff={q.difficulty}\n{q.question}\n")
    for s in tr.steps:
        print(f"  {s.step:02d} {s.tool:6s} ok={s.ok} n={s.n_results} "
              f"{s.args.get('query', '') or s.args.get('url', '')}"[:120])
    print(f"\n答案：{tr.answer}")
    print(f"coverage={sc.coverage} matched={sc.matched} missed={sc.missed}")
    print(f"ledger={env.ledger.to_dict()}")
    return 0


def cmd_eval(cfg: Dict[str, Any], out: str) -> int:
    built = build_all(cfg)
    ec = EvalConfig(group_size=int(dig(cfg, "eval.group_size", 4)))
    result = run_suite(built.env, built.questions, _policy_factory(cfg), ec)
    md = render_markdown(result.to_dict())
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(md, encoding="utf-8")
    print(json.dumps(result.summary, ensure_ascii=False, indent=2))
    print(f"\n报告已写入 {out}")
    return 0


def cmd_serve(cfg: Dict[str, Any], host: str, port: int) -> int:
    from .server.http import serve

    chunks, index, _ = build_index(cfg)
    env = build_env(cfg, chunks, index)
    print(f"serving on http://{host}:{port}  (index={index.stats()})")
    serve(env, host=host, port=port)
    return 0


def cmd_version() -> int:
    print(f"envforge {__version__}")
    return 0


# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="envforge", description="离线检索环境编译器")
    ap.add_argument("--config", default=None, help="配置文件路径（YAML）")
    ap.add_argument("--log", default=None, help="debug/info/warn/error")
    sub = ap.add_subparsers(dest="cmd")

    sub.add_parser("doctor", help="环境自检")
    p = sub.add_parser("build-index", help="构建索引")
    p.add_argument("--out", default="artifacts/index")
    p = sub.add_parser("gen-questions", help="生成问题集")
    p.add_argument("--out", default="artifacts/questions.jsonl")
    p = sub.add_parser("run", help="跑单题")
    p.add_argument("--qid", default="")
    p = sub.add_parser("eval", help="跑评测")
    p.add_argument("--out", default="artifacts/eval_report.md")
    p = sub.add_parser("bench", help="跑基准")
    p.add_argument("--out", default="artifacts/bench.json")
    p = sub.add_parser("serve", help="HTTP 服务")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8080)
    sub.add_parser("version", help="版本")
    return ap


def main(argv: List[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.log:
        set_level(args.log)
    cfg = load_config(args.config)
    cmd = args.cmd or "doctor"

    if cmd == "version":
        return cmd_version()
    try:
        if cmd == "doctor":
            return cmd_doctor(cfg)
        if cmd == "build-index":
            return cmd_build_index(cfg, args.out)
        if cmd == "gen-questions":
            return cmd_gen_questions(cfg, args.out)
        if cmd == "run":
            return cmd_run(cfg, args.qid)
        if cmd == "eval":
            return cmd_eval(cfg, args.out)
        if cmd == "bench":
            from .bench import run_bench

            res = run_bench(cfg)
            Path(args.out).parent.mkdir(parents=True, exist_ok=True)
            Path(args.out).write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0
        if cmd == "serve":
            return cmd_serve(cfg, args.host, args.port)
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    return 0
