#!/usr/bin/env python3
"""单独校验 README / INTRO 里的链接（发布前快速跑）。"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from scripts.check_docs import check  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(check())
