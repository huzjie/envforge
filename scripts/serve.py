#!/usr/bin/env python3
"""起 HTTP 服务。用法: python scripts/serve.py [config.yaml] [port]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from envforge.cli import main  # noqa: E402

if __name__ == "__main__":
    args = sys.argv[1:]
    cfg = args[0] if args else None
    port = args[1] if len(args) > 1 else "8080"
    base = ["--config", cfg] if cfg else []
    raise SystemExit(main(base + ["serve", "--port", port]))
