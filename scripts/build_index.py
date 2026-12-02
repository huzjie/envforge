#!/usr/bin/env python3
"""构建索引与快照。用法: python scripts/build_index.py [config.yaml]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from envforge.cli import main  # noqa: E402

if __name__ == "__main__":
    cfg = sys.argv[1] if len(sys.argv) > 1 else None
    raise SystemExit(main((["--config", cfg] if cfg else []) + ["build-index"]))
