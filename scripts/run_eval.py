#!/usr/bin/env python3
"""跑评测并输出 Markdown。用法: python scripts/run_eval.py [config.yaml] [out.md]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from envforge.cli import main  # noqa: E402

if __name__ == "__main__":
    args = sys.argv[1:]
    cfg = args[0] if args else None
    out = args[1] if len(args) > 1 else "artifacts/eval_report.md"
    base = ["--config", cfg] if cfg else []
    raise SystemExit(main(base + ["eval", "--out", out]))
