"""CSV 输出（指标表导出用）。"""
from __future__ import annotations

import csv
from pathlib import Path
from typing import Any, Dict, Iterable, List, Sequence


def write_csv(path: str | Path, rows: Iterable[Dict[str, Any]],
              columns: Sequence[str] | None = None) -> int:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    data: List[Dict[str, Any]] = list(rows)
    if columns is None:
        cols: List[str] = []
        for r in data:
            for k in r:
                if k not in cols:
                    cols.append(k)
    else:
        cols = list(columns)
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        for r in data:
            w.writerow({k: r.get(k, "") for k in cols})
    return len(data)
