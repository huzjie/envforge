"""路径与文件发现。os.walk 一律用剪枝，别用 in dirpath 判断。"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Iterable, List

SKIP_DIRS = {"__pycache__", ".git", ".mypy_cache", "_gen", "artifacts", "node_modules"}


def iter_files(root: str | os.PathLike, suffix: Iterable[str] = (".md", ".txt")) -> List[Path]:
    rootp = Path(root)
    out: List[Path] = []
    if not rootp.exists():
        return out
    suffixes = tuple(s.lower() for s in suffix)
    for dirpath, dirnames, filenames in os.walk(rootp):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in sorted(filenames):
            if name.lower().endswith(suffixes):
                out.append(Path(dirpath) / name)
    return out


def rel(path: str | os.PathLike, root: str | os.PathLike) -> str:
    try:
        return str(Path(path).resolve().relative_to(Path(root).resolve())).replace("\\", "/")
    except ValueError:
        return str(path).replace("\\", "/")


def ensure_dir(path: str | os.PathLike) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p
