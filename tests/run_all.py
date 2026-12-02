#!/usr/bin/env python3
"""不装 pytest 也能跑：python tests/run_all.py"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = loader.discover(start_dir=str(ROOT / "tests"), pattern="test_*.py", top_level_dir=str(ROOT))
    runner = unittest.TextTestRunner(verbosity=2)
    res = runner.run(suite)
    print(f"\nrun={res.testsRun} failures={len(res.failures)} errors={len(res.errors)}")
    raise SystemExit(0 if res.wasSuccessful() else 1)
