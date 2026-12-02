#!/usr/bin/env python3
"""导出若干条轨迹为 JSONL，供人工审阅（答案 + 工具序列 + 覆盖率）。"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from envforge.agents.loop import ResearchAgent  # noqa: E402
from envforge.agents.policy import HeuristicPolicy  # noqa: E402
from envforge.config import load_config  # noqa: E402
from envforge.pipeline import build_all  # noqa: E402
from envforge.questions.rubric import score_answer  # noqa: E402


def main(out: str = "artifacts/traces.jsonl", n: int = 8) -> int:
    cfg = load_config(sys.argv[1] if len(sys.argv) > 1 else None)
    built = build_all(cfg)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        for q in built.questions[:n]:
            built.env.reset_ledger()
            tr = ResearchAgent(HeuristicPolicy(), built.env).run(q)
            sc = score_answer(tr.answer, q.rubric)
            rec = q.to_dict()
            rec["trace"] = tr.to_dict()
            rec["coverage"] = sc.coverage
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
