#!/usr/bin/env python3
"""检查文档内相对链接是否断链。CI 跑这个。"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def check() -> int:
    broken = []
    n = 0
    for md in sorted(ROOT.rglob("*.md")):
        if any(p in {".git", "_gen", "artifacts", "node_modules"} for p in md.parts):
            continue
        text = md.read_text(encoding="utf-8", errors="replace")
        for _, target in LINK.findall(text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path = target.split("#")[0].strip()
            if not path:
                continue
            n += 1
            cand = (md.parent / path).resolve()
            if not cand.exists():
                broken.append(f"{md.relative_to(ROOT)} -> {target}")
    print(f"checked {n} relative links, broken {len(broken)}")
    for b in broken:
        print("  BROKEN", b)
    return 0 if not broken else 1


if __name__ == "__main__":
    raise SystemExit(check())
